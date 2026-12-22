import uuid

from fastapi import APIRouter

from app.agent.graph import run_agent_turn
from app.schemas.chat import ChatRequest, ChatResponse

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
def chat_with_assistant(payload: ChatRequest) -> ChatResponse:
    conversation_id = payload.conversation_id or f"conv-{uuid.uuid4().hex[:12]}"
    result = run_agent_turn(
        message=payload.message,
        conversation_id=conversation_id,
        selected_table_id=payload.selected_table_id,
    )
    return ChatResponse(**result)
