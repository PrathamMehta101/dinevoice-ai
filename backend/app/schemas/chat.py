from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=1000)
    conversation_id: str | None = Field(default=None, max_length=100)
    selected_table_id: str | None = Field(default=None, max_length=20)


class ChatResponse(BaseModel):
    conversation_id: str
    reply: str
    error: str | None = None
