from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.core.json_safety import JsonDataError, validate_json_object
from app.core.memory_types import MemoryType

MEMORY_CONTENT_MAX_CHARS = 10_000
MEMORY_METADATA_MAX_BYTES = 16_384


class MemoryCreate(BaseModel):
    memory_type: MemoryType
    content: str = Field(min_length=1, max_length=MEMORY_CONTENT_MAX_CHARS)
    conversation_id: uuid.UUID | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    importance: int | None = Field(default=None, ge=1, le=5)

    @field_validator("content")
    @classmethod
    def _nonblank_content(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("content must not be blank")
        return value

    @field_validator("metadata")
    @classmethod
    def _valid_metadata(cls, value: dict[str, Any]) -> dict[str, Any]:
        try:
            return validate_json_object(value, max_bytes=MEMORY_METADATA_MAX_BYTES, label="metadata")
        except JsonDataError as exc:
            raise ValueError(str(exc)) from exc


class MemoryUpdate(BaseModel):
    memory_type: MemoryType | None = None
    content: str | None = Field(default=None, min_length=1, max_length=MEMORY_CONTENT_MAX_CHARS)
    conversation_id: uuid.UUID | None = None
    metadata: dict[str, Any] | None = None
    importance: int | None = Field(default=None, ge=1, le=5)

    @field_validator("content")
    @classmethod
    def _nonblank_content(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("content must not be blank")
        return value

    @field_validator("metadata")
    @classmethod
    def _valid_metadata(cls, value: dict[str, Any] | None) -> dict[str, Any] | None:
        if value is None:
            return value
        try:
            return validate_json_object(value, max_bytes=MEMORY_METADATA_MAX_BYTES, label="metadata")
        except JsonDataError as exc:
            raise ValueError(str(exc)) from exc

    @model_validator(mode="after")
    def _not_empty(self) -> MemoryUpdate:
        if not self.model_fields_set:
            raise ValueError("at least one field must be provided")
        for field in ("memory_type", "content", "metadata"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
        return self


class MemoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    project_id: uuid.UUID
    conversation_id: uuid.UUID | None
    memory_type: MemoryType
    content: str
    metadata: dict[str, Any] = Field(validation_alias="metadata_json")
    importance: int | None
    created_at: datetime
    updated_at: datetime


class ProjectContextUpdate(BaseModel):
    context: dict[str, Any]

    @field_validator("context")
    @classmethod
    def _json_safe_context(cls, value: dict[str, Any]) -> dict[str, Any]:
        try:
            return validate_json_object(value, max_bytes=65_536, label="context")
        except JsonDataError as exc:
            raise ValueError(str(exc)) from exc


class ProjectContextOut(BaseModel):
    project_id: uuid.UUID
    context: dict[str, Any]
