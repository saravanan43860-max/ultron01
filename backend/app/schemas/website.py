"""Website Agent schemas: specification, generation/validation/build results, artifacts, edits."""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

WebsiteProjectType = Literal["static", "react", "nextjs"]
WebsiteStatus = Literal["draft", "generating", "validating", "building", "fixing", "ready", "failed"]


class WebsiteSpecification(BaseModel):
    """Structured requirements for a website, derived from the user's request (never free-form only)."""

    project_name: str = Field(max_length=120)
    description: str = ""
    pages: list[str] = Field(default_factory=lambda: ["Home"])
    sections: list[str] = Field(default_factory=list)
    features: list[str] = Field(default_factory=list)
    styling_requirements: list[str] = Field(default_factory=list)
    responsive: bool = True
    accessibility_requirements: list[str] = Field(default_factory=list)
    dependencies: list[str] = Field(default_factory=list)
    assets: list[str] = Field(default_factory=list)
    color_preferences: list[str] = Field(default_factory=list)
    typography: str | None = None
    navigation: list[str] = Field(default_factory=list)
    functionality: list[str] = Field(default_factory=list)
    user_requirements: list[str] = Field(default_factory=list)
    requested_project_type: WebsiteProjectType | None = Field(
        default=None, description="Set only if the user explicitly named a technology (e.g. 'use React')."
    )

    @field_validator("pages")
    @classmethod
    def _at_least_home(cls, v: list[str]) -> list[str]:
        return v or ["Home"]


class FileWrite(BaseModel):
    path: str  # workspace-relative, forward slashes
    content: str


class EditPlan(BaseModel):
    """Structured output the AI produces to edit an existing website: only the files that must change."""

    summary: str
    files: list[FileWrite] = Field(min_length=1, max_length=20)


class GenerationResult(BaseModel):
    success: bool
    project_type: WebsiteProjectType
    workspace_id: str
    files_created: list[str] = Field(default_factory=list)
    message: str = ""


class ValidationIssue(BaseModel):
    path: str | None = None
    problem: str


class ValidationResult(BaseModel):
    valid: bool
    issues: list[ValidationIssue] = Field(default_factory=list)


class ExecResult(BaseModel):
    ran: bool  # False when no command needed to run (e.g. static sites) or the executor is unavailable
    exit_code: int | None = None
    stdout: str = ""
    stderr: str = ""
    timed_out: bool = False

    @property
    def ok(self) -> bool:
        return not self.ran or self.exit_code == 0


class FixAttempt(BaseModel):
    attempt: int
    problem: str
    action: str


class WebsiteBuildOutcome(BaseModel):
    status: WebsiteStatus
    validation: ValidationResult
    build: ExecResult
    fix_attempts: list[FixAttempt] = Field(default_factory=list)


class WebsiteArtifact(BaseModel):
    artifact_type: Literal["website"] = "website"
    project_type: WebsiteProjectType
    workspace_id: str
    files: list[str] = Field(default_factory=list)
    status: WebsiteStatus
    preview_url: str | None = None
    zip_path: str | None = None


class WebsiteCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str = ""
    requirements: list[str] = Field(default_factory=list)
    parameters: dict[str, str] = Field(default_factory=dict)


class WebsiteEditRequest(BaseModel):
    instruction: str = Field(min_length=1, max_length=4000)


class WebsiteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    project_id: uuid.UUID
    name: str
    project_type: WebsiteProjectType
    status: WebsiteStatus
    workspace_id: str
    files: list[str] = Field(default_factory=list)
    created_at: datetime

    @classmethod
    def from_model(cls, w: Any, files: list[str]) -> "WebsiteOut":
        return cls(
            id=w.id, project_id=w.project_id, name=w.name, project_type=w.project_type,
            status=w.status, workspace_id=w.workspace_id, files=files, created_at=w.created_at,
        )


class ExportResult(BaseModel):
    success: bool
    zip_path: str | None = None
    size: int | None = None
    message: str = ""


class PreviewResult(BaseModel):
    status: Literal["ready", "unavailable"]
    preview_url: str | None = None
    message: str = ""
