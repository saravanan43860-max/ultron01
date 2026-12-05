from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.artifact_types import ArtifactType
from app.core.json_safety import JsonDataError, validate_json_object

ARTIFACT_METADATA_MAX_BYTES = 16_384
ARTIFACT_NAME_MAX_CHARS = 200
ARTIFACT_LOCATION_MAX_CHARS = 500


class ArtifactCreate(BaseModel):
    name: str = Field(min_length=1, max_length=ARTIFACT_NAME_MAX_CHARS)
    artifact_type: ArtifactType
    location: str = Field(min_length=1, max_length=ARTIFACT_LOCATION_MAX_CHARS)
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("name")
    @classmethod
    def _nonblank_name(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("name must not be blank")
        return value.strip()

    @field_validator("location")
    @classmethod
    def _relative_location(cls, value: str) -> str:
        from app.services.workspace import WorkspaceSecurityError, validate_relative_path

        try:
            return str(validate_relative_path(value))
        except WorkspaceSecurityError as exc:
            raise ValueError("location must be a safe workspace-relative path") from exc

    @field_validator("metadata")
    @classmethod
    def _safe_metadata(cls, value: dict[str, Any]) -> dict[str, Any]:
        try:
            return validate_json_object(value, max_bytes=ARTIFACT_METADATA_MAX_BYTES, label="metadata")
        except JsonDataError as exc:
            raise ValueError(str(exc)) from exc


class ArtifactVersionCreate(BaseModel):
    location: str | None = Field(default=None, min_length=1, max_length=ARTIFACT_LOCATION_MAX_CHARS)
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("location")
    @classmethod
    def _relative_location(cls, value: str | None) -> str | None:
        if value is None:
            return None
        from app.services.workspace import WorkspaceSecurityError, validate_relative_path

        try:
            return str(validate_relative_path(value))
        except WorkspaceSecurityError as exc:
            raise ValueError("location must be a safe workspace-relative path") from exc

    @field_validator("metadata")
    @classmethod
    def _safe_metadata(cls, value: dict[str, Any]) -> dict[str, Any]:
        try:
            return validate_json_object(value, max_bytes=ARTIFACT_METADATA_MAX_BYTES, label="metadata")
        except JsonDataError as exc:
            raise ValueError(str(exc)) from exc


class ArtifactVersionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    artifact_id: uuid.UUID
    version_number: int
    location: str
    metadata: dict[str, Any] = Field(validation_alias="metadata_json")
    created_at: datetime


class ArtifactOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    project_id: uuid.UUID
    name: str
    artifact_type: ArtifactType
    location: str
    metadata: dict[str, Any] = Field(validation_alias="metadata_json")
    created_at: datetime
    updated_at: datetime

