"""Image Agent schemas. Unlike Website/Document/Excel/PowerPoint, there is no deterministic local renderer for
pixels - an ImageSpecification describes WHAT to ask a real image-generation provider for, not something that can
be rendered offline. Generation/editing always goes through the ImageProvider abstraction (services/image_provider.py).
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

ImageOperation = Literal["generate", "edit", "variation"]
ImageFormat = Literal["png", "jpeg", "webp"]
ImageStatus = Literal["draft", "generating", "validating", "ready", "failed"]


class ImageSpecification(BaseModel):
    prompt: str = Field(min_length=1, max_length=2000)
    negative_prompt: str | None = Field(default=None, max_length=2000)
    operation: ImageOperation = "generate"
    style: str | None = Field(default=None, max_length=200)
    # These are a loose SANITY ceiling, not the deployment's real limit - they exist only to reject nonsensical
    # values (negative, zero, or absurdly large numbers that could cause problems downstream), never to be the
    # boundary a well-behaved request is expected to respect. The actual, administrator-configured limit
    # (IMAGE_MAX_WIDTH/HEIGHT/COUNT, generally much smaller) is enforced by ImageAgent, which CLAMPS an
    # oversized-but-structurally-valid LLM response down to size after it passes this schema, rather than
    # rejecting it outright. Keeping the schema bound wide enough to admit any plausible model response is what
    # lets that clamping logic ever run - a tight schema bound here would reject the value before the agent
    # could normalize it.
    width: int = Field(default=1024, ge=64, le=16384)
    height: int = Field(default=1024, ge=64, le=16384)
    number_of_images: int = Field(default=1, ge=1, le=100)
    output_format: ImageFormat = "png"
    input_image: str | None = None  # workspace-relative path; required for operation="edit"/"variation"
    output_filename: str | None = None


class ImageEditPlan(BaseModel):
    """Structured output the LLM produces when interpreting an edit/variation instruction into a refined spec."""

    summary: str
    specification: ImageSpecification


class GenerationResult(BaseModel):
    success: bool
    workspace_id: str
    filenames: list[str] = Field(default_factory=list)
    message: str = ""


class ValidationIssue(BaseModel):
    problem: str


class ValidationResult(BaseModel):
    valid: bool
    issues: list[ValidationIssue] = Field(default_factory=list)


class ImageCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    requirements: list[str] = Field(default_factory=list)
    parameters: dict[str, str] = Field(default_factory=dict)


class ImageEditRequest(BaseModel):
    instruction: str = Field(min_length=1, max_length=4000)


class ImageAssetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    project_id: uuid.UUID
    operation: ImageOperation
    prompt: str
    status: ImageStatus
    workspace_id: str
    version: int
    width: int
    height: int
    format: str
    files: list[str] = Field(default_factory=list)
    created_at: datetime

    @classmethod
    def from_model(cls, a: Any, files: list[str]) -> "ImageAssetOut":
        return cls(
            id=a.id, project_id=a.project_id, operation=a.operation, prompt=a.prompt, status=a.status,
            workspace_id=a.workspace_id, version=a.version, width=a.width, height=a.height, format=a.format,
            files=files, created_at=a.created_at,
        )


class ImageExportResult(BaseModel):
    success: bool
    filename: str | None = None
    size: int | None = None
    message: str = ""
