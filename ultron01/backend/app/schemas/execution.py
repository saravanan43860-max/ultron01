"""Execution-side schemas: tool results, plans and persisted task views."""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.understanding import PlannedTask

TaskStatus = Literal["pending", "running", "succeeded", "failed", "unavailable", "skipped"]


class Artifact(BaseModel):
    """Reference to something a tool produced (file, project, image). Populated from Phase 4 onward."""

    kind: str
    filename: str | None = None
    file_id: str | None = None


class ToolResult(BaseModel):
    status: Literal["succeeded", "failed", "unavailable"]
    summary: str = ""
    data: dict[str, Any] = Field(default_factory=dict)
    artifacts: list[Artifact] = Field(default_factory=list)
    error_code: str | None = None
    message: str | None = None
    retryable: bool = False
    state_patch: dict[str, Any] = Field(default_factory=dict)

    @classmethod
    def ok(
        cls, summary: str = "", data: dict[str, Any] | None = None, artifacts: list[Artifact] | None = None,
        state_patch: dict[str, Any] | None = None,
    ) -> "ToolResult":
        return cls(status="succeeded", summary=summary, data=data or {}, artifacts=artifacts or [], state_patch=state_patch or {})

    @classmethod
    def fail(cls, code: str, message: str, retryable: bool = False) -> "ToolResult":
        return cls(status="failed", error_code=code, message=message, retryable=retryable)

    @classmethod
    def unavailable(cls, message: str) -> "ToolResult":
        return cls(status="unavailable", error_code="TOOL_NOT_AVAILABLE", message=message)


class PlanStep(BaseModel):
    order: int
    task: PlannedTask
    tool: str


class ExecutionPlan(BaseModel):
    steps: list[PlanStep]


class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    run_id: uuid.UUID | None
    local_id: str | None
    kind: str
    status: str
    params: dict[str, Any]
    result: dict[str, Any] | None
    created_at: datetime
