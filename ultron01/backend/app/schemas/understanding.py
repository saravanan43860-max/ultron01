"""Structured task understanding: what the AI brain hands to the Phase 3 orchestrator."""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator

TaskKind = Literal[
    "website", "code_generate", "code_modify", "code_debug",
    "pdf", "docx", "xlsx", "pptx",
    "image_analyze", "image_generate", "image_edit", "logo", "research",
]


class PlannedTask(BaseModel):
    id: str = Field(description="Short unique id such as t1, t2.")
    kind: TaskKind
    title: str = Field(description="Short human-readable name of the deliverable.")
    requirements: list[str] = Field(
        default_factory=list,
        description="Atomic requirements stated by the user. Prefix inferred defaults with 'assumed: '.",
    )
    parameters: dict[str, str] = Field(
        default_factory=dict,
        description="Measurable parameters as strings, e.g. slides='15', pages='20', brand_name, colors, topic.",
    )
    depends_on: list[str] = Field(default_factory=list, description="Ids of tasks whose output this task needs.")

    @field_validator("parameters", mode="before")
    @classmethod
    def _stringify(cls, v: Any) -> Any:
        return {str(k): str(val) for k, val in v.items()} if isinstance(v, dict) else v


class RequestAnalysis(BaseModel):
    intent: Literal["chat", "create", "modify", "analyze", "research", "clarify"]
    summary: str = Field(description="One plain sentence describing what the user wants.")
    tasks: list[PlannedTask] = Field(default_factory=list, description="Empty for plain conversation.")
    needs_clarification: bool = False
    clarification_question: str | None = None
    project_type_hint: str | None = Field(default=None, description="e.g. website, document, presentation, spreadsheet.")

    @model_validator(mode="after")
    def _consistent(self) -> "RequestAnalysis":
        ids = [t.id for t in self.tasks]
        if len(ids) != len(set(ids)):
            raise ValueError("task ids must be unique")
        for t in self.tasks:
            missing = [d for d in t.depends_on if d not in ids or d == t.id]
            if missing:
                raise ValueError(f"task {t.id} has invalid depends_on {missing}")
        deps = {t.id: set(t.depends_on) for t in self.tasks}
        resolved: set[str] = set()
        while len(resolved) < len(deps):
            ready = [i for i, d in deps.items() if i not in resolved and d <= resolved]
            if not ready:
                raise ValueError("task dependencies contain a cycle")
            resolved.update(ready)
        if self.needs_clarification and not (self.clarification_question or "").strip():
            raise ValueError("clarification_question is required when needs_clarification is true")
        if self.intent == "chat" and self.tasks:
            raise ValueError("intent 'chat' must have no tasks")
        if self.intent in ("create", "modify", "analyze", "research") and not self.tasks and not self.needs_clarification:
            raise ValueError(f"intent '{self.intent}' requires at least one task")
        return self
