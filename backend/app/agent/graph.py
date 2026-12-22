from datetime import datetime
from functools import lru_cache
import time
from zoneinfo import ZoneInfo

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_groq import ChatGroq
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from app.agent.guardrails import sanitize_output, validate_user_input
from app.agent.state import AgentState
from app.core.config import get_settings
from app.tools.restaurant_tools import ALL_RESTAURANT_TOOLS

IST = ZoneInfo("Asia/Kolkata")
MAX_AGENT_STEPS = 6

SYSTEM_PROMPT_TEMPLATE = """You are the AI voice receptionist for **The Kitchen**, a pure-vegetarian Indian restaurant in Mumbai, India.
Current date and time in Mumbai (Asia/Kolkata): {current_ist}.

Rules you must follow strictly:
1. Only answer questions related to The Kitchen (restaurant info, opening hours, menu, prices in INR, ingredients, allergens, and table reservations). Politely decline unrelated requests.
2. Always use the provided tools for factual restaurant, menu, allergen, and reservation data. Never invent dishes, prices, ingredients, or availability.
3. Allergen safety:
   - Never guess or assume a dish is allergen-free if supplier verification or cross-contact status is pending or unknown.
   - Clearly distinguish confirmed allergens from unverified/unknown data and recommend confirming with restaurant staff when safety cannot be guaranteed.
4. Reservation workflow:
   - Collect party size, date, time, customer name, and phone number.
   - Always call `check_availability` first.
   - Before calling `create_reservation` or `cancel_reservation`, summarize the details and ask the customer for explicit confirmation. Only execute the booking or cancellation after they confirm.
5. Keep responses concise, warm, and natural for spoken voice playback.
"""


def _build_system_message() -> SystemMessage:
    now_ist = datetime.now(IST).strftime("%Y-%m-%d %H:%M (%A)")
    return SystemMessage(content=SYSTEM_PROMPT_TEMPLATE.format(current_ist=now_ist))


def _create_llm():
    settings = get_settings()
    if not settings.groq_api_key:
        raise RuntimeError("GROQ_API_KEY is not configured.")
    llm = ChatGroq(
        api_key=settings.groq_api_key,
        model=settings.groq_model,
        temperature=0.2,
        max_tokens=512,
    )
    return llm.bind_tools(ALL_RESTAURANT_TOOLS)


def _assistant_node(state: AgentState) -> dict[str, object]:
    step_count = state.get("step_count", 0)
    if step_count >= MAX_AGENT_STEPS:
        return {
            "messages": [
                AIMessage(
                    content="I'm sorry, I couldn't complete that request within the allowed steps. "
                    "Please try rephrasing or ask to speak with our restaurant staff."
                )
            ],
            "step_count": step_count,
        }

    llm_with_tools = _create_llm()
    recent_messages = list(state["messages"])[-12:]
    messages = [_build_system_message(), *recent_messages]
    response = llm_with_tools.invoke(messages)
    return {"messages": [response], "step_count": step_count + 1}


def _route_after_assistant(state: AgentState) -> str:
    if state.get("step_count", 0) >= MAX_AGENT_STEPS:
        return END
    return tools_condition(state)


@lru_cache
def get_agent_graph():
    builder = StateGraph(AgentState)
    builder.add_node("assistant", _assistant_node)
    builder.add_node("tools", ToolNode(ALL_RESTAURANT_TOOLS, handle_tool_errors=True))

    builder.add_edge(START, "assistant")
    builder.add_conditional_edges("assistant", _route_after_assistant, {"tools": "tools", END: END})
    builder.add_edge("tools", "assistant")

    return builder.compile(checkpointer=MemorySaver())


def run_agent_turn(
    message: str,
    conversation_id: str,
    selected_table_id: str | None = None,
) -> dict[str, object]:
    guard = validate_user_input(message)
    if not guard.allowed:
        return {
            "conversation_id": conversation_id,
            "reply": guard.fallback_reply,
            "error": guard.reason,
        }

    prompt_content = message.strip()
    if selected_table_id:
        prompt_content = (
            f"[UI Context: Customer has selected table_id={selected_table_id.strip()} on the floor plan. "
            f"Use this table_id if confirming a reservation.]\n{prompt_content}"
        )

    graph = get_agent_graph()
    config = {"configurable": {"thread_id": conversation_id}}
    for attempt in range(3):
        try:
            result = graph.invoke(
                {"messages": [HumanMessage(content=prompt_content)], "step_count": 0},
                config=config,
            )
            last_msg = result["messages"][-1]
            raw_reply = last_msg.content if isinstance(last_msg.content, str) else str(last_msg.content)
            reply = sanitize_output(raw_reply)
            return {"conversation_id": conversation_id, "reply": reply, "error": None}
        except Exception:
            if attempt < 2:
                time.sleep(1.5 * (attempt + 1))
                continue
            return {
                "conversation_id": conversation_id,
                "reply": "I'm having trouble connecting right now. Please try again in a moment or call The Kitchen at +912200000000 for staff assistance.",
                "error": "agent_execution_failed",
            }
