from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from pydantic import BaseModel, Field

from app.providers import LLMProvider
from app.providers.base import inline_refs
from app.schemas.execution import ToolResult
from app.schemas.understanding import PlannedTask


class ToolError(Exception):
    """Raised by a tool for an expected failure. `retryable` tells the orchestrator whether trying again can help."""

    def __init__(self, code: str, message: str, *, retryable: bool = False) -> None:
        super().__init__(message)
        self.code, self.message, self.retryable = code, message, retryable


class TaskToolInput(BaseModel):
    """Structured input every tool receives, derived from the planned task."""

    title: str
    requirements: list[str] = Field(default_factory=list)
    parameters: dict[str, str] = Field(default_factory=dict)


@dataclass
class ToolContext:
    project_id: uuid.UUID
    conversation_id: uuid.UUID
    task: PlannedTask
    dependencies: dict[str, ToolResult] = field(default_factory=dict)  # results of tasks this one depends on
    project_state: dict[str, Any] = field(default_factory=dict)
    provider: LLMProvider | None = None
    attempt: int = 1

    @property
    def input(self) -> TaskToolInput:
        return TaskToolInput(title=self.task.title, requirements=self.task.requirements, parameters=self.task.parameters)


class Tool(ABC):
    name: str
    description: str
    kinds: tuple[str, ...]
    available: bool = True
    input_schema: type[BaseModel] = TaskToolInput

    @abstractmethod
    async def run(self, ctx: ToolContext) -> ToolResult: ...

    def spec(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "task_kinds": list(self.kinds),
            "available": self.available,
            "input_schema": inline_refs(self.input_schema.model_json_schema()),
        }


class UnavailableTool(Tool):
    """Honest placeholder for a capability that is not built yet. It never produces output or pretends to."""

    available = False

    def __init__(self, name: str, description: str, kinds: tuple[str, ...], phase: int | None) -> None:
        self.name, self.description, self.kinds, self.phase = name, description, kinds, phase

    async def run(self, ctx: ToolContext) -> ToolResult:
        when = f"planned for Phase {self.phase}" if self.phase else "planned for a later phase"
        return ToolResult.unavailable(f"{self.description} is not available in this build yet ({when}). Nothing was created.")
