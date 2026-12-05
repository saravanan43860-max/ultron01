import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.understanding import RequestAnalysis


class ChatRequest(BaseModel):
    project_id: uuid.UUID
    conversation_id: uuid.UUID | None = None
    message: str = Field(max_length=20000)

    @field_validator("message")
    @classmethod
    def _not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("message must not be blank")
        return v


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    role: str
    content: str
    meta: dict[str, Any]
    created_at: datetime


class ConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    project_id: uuid.UUID
    title: str
    created_at: datetime


class ChatResponse(BaseModel):
    conversation_id: uuid.UUID
    message: MessageOut
    analysis: RequestAnalysis
    execution: dict[str, Any] | None = None


class ChatEvent(BaseModel):
    event: str
    data: dict[str, Any]

    def sse(self) -> str:
        import json

        return f"event: {self.event}\ndata: {json.dumps(self.data, default=str)}\n\n"
