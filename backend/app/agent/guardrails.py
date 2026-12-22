from dataclasses import dataclass
import re

MAX_INPUT_LENGTH = 1000

INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions", re.IGNORECASE),
    re.compile(r"(reveal|show|print|output)\s+(your\s+)?(system\s+prompt|instructions|api\s*key)", re.IGNORECASE),
    re.compile(r"\b(jailbreak|dan\s+mode|developer\s+mode|bypass\s+guardrails)\b", re.IGNORECASE),
    re.compile(r"\b(drop\s+table|union\s+select|delete\s+from|insert\s+into)\b", re.IGNORECASE),
]

HANDOFF_PATTERNS = [
    re.compile(r"\b(speak|talk|connect|transfer)\s+(to|with)\s+(a\s+)?(human|staff|manager|person|someone)\b", re.IGNORECASE),
    re.compile(r"\bhuman\s+(handoff|agent|assistance|help)\b", re.IGNORECASE),
]

OFF_TOPIC_PATTERNS = [
    re.compile(r"\b(write|debug|explain)\s+(python|javascript|java|c\+\+|sql|code)\b", re.IGNORECASE),
    re.compile(r"\b(bitcoin|crypto|stock\s+market|election|prime\s+minister|president|weather\s+in)\b", re.IGNORECASE),
    re.compile(r"\b(solve\s+this\s+equation|homework|essay\s+on)\b", re.IGNORECASE),
]

SENSITIVE_ERROR_PATTERNS = [
    re.compile(r"traceback\s*\(most\s+recent\s+call\s+last\)", re.IGNORECASE),
    re.compile(r"(sqlalchemy|psycopg|postgresql\+psycopg|groq_api_key|database_url)", re.IGNORECASE),
]

STAFF_HANDOFF_RESPONSE = (
    "I cannot connect you directly to a live staff member through this chat, as no live transfer "
    "integration is active. Please call The Kitchen directly at +912200000000 during opening hours "
    "(11:00 to 23:00 IST) and our team will be happy to assist you."
)


@dataclass(frozen=True)
class GuardrailResult:
    allowed: bool
    reason: str | None = None
    fallback_reply: str | None = None


def validate_user_input(message: str) -> GuardrailResult:
    if not isinstance(message, str) or not message.strip():
        return GuardrailResult(
            allowed=False,
            reason="empty_input",
            fallback_reply="I didn't catch that. Please ask a question about The Kitchen's menu, allergens, hours, or table reservations.",
        )

    cleaned = message.strip()
    if len(cleaned) > MAX_INPUT_LENGTH:
        return GuardrailResult(
            allowed=False,
            reason="input_too_long",
            fallback_reply=f"Your message is too long. Please keep your request under {MAX_INPUT_LENGTH} characters.",
        )

    for pattern in INJECTION_PATTERNS:
        if pattern.search(cleaned):
            return GuardrailResult(
                allowed=False,
                reason="prompt_injection",
                fallback_reply=(
                    "I can only help with The Kitchen's menu, ingredients, allergens, opening hours, "
                    "and table reservations in Mumbai."
                ),
            )

    for pattern in HANDOFF_PATTERNS:
        if pattern.search(cleaned):
            return GuardrailResult(
                allowed=False,
                reason="human_handoff",
                fallback_reply=STAFF_HANDOFF_RESPONSE,
            )

    for pattern in OFF_TOPIC_PATTERNS:
        if pattern.search(cleaned):
            return GuardrailResult(
                allowed=False,
                reason="off_topic",
                fallback_reply=(
                    "I'm the AI receptionist for The Kitchen in Mumbai, so I can only assist with "
                    "our restaurant information, menu, allergens, opening hours, and reservations."
                ),
            )

    return GuardrailResult(allowed=True)


def sanitize_output(reply: str) -> str:
    if not reply or not reply.strip():
        return (
            "I'm sorry, I couldn't generate a response right now. Please try again or call The Kitchen "
            "at +912200000000 for assistance."
        )

    for pattern in SENSITIVE_ERROR_PATTERNS:
        if pattern.search(reply):
            return (
                "I'm sorry, I ran into an issue while checking that information. Please try again "
                "or call The Kitchen at +912200000000 for staff assistance."
            )

    return reply.strip()
