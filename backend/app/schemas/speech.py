from pydantic import BaseModel, Field


class TranscriptionResponse(BaseModel):
    text: str
    language: str
    provider: str


class TTSRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=1500)
    voice: str | None = Field(default=None, max_length=80)


class TTSResponse(BaseModel):
    text: str
    audio_base64: str | None = None
    content_type: str | None = None
    voice: str
    provider: str
    fallback_text_only: bool = False
