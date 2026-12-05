import uuid

from pydantic import BaseModel, Field


class ConversationSummaryOut(BaseModel):
    project_id: uuid.UUID
    conversation_id: uuid.UUID
    summary: str
    summarized_through_position: int = Field(ge=0)
    source_truncated: bool
    current: bool
    updated: bool = False
