from pydantic import BaseModel


class TranscriptionResponse(BaseModel):
    text: str
    language: str
    provider: str
