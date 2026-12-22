from pydantic import BaseModel


class VoiceTurnResponse(BaseModel):
    conversation_id: str
    transcript: str
    reply: str
    audio_base64: str | None = None
    content_type: str | None = None
    fallback_text_only: bool = False
    error: str | None = None
