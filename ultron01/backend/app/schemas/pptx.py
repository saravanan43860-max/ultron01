"""PowerPoint Agent schemas: a structured PresentationSpecification is the single source of truth the renderer
consumes, same principle as documents/excel/websites - generation never depends on the LLM at render time.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

SlideLayout = Literal[
    "title", "title_content", "section", "two_content", "comparison", "image_text", "table", "chart",
    "timeline", "process", "diagram", "quote", "summary", "closing",
]
Theme = Literal["professional", "academic", "minimal", "modern", "corporate", "dark"]
PptxChartType = Literal["bar", "column", "line", "pie"]
PptxStatus = Literal["draft", "generating", "validating", "ready", "failed"]


class SlideTableSpec(BaseModel):
    headers: list[str] = Field(min_length=1, max_length=12)
    rows: list[list[str]] = Field(default_factory=list, max_length=50)

    @model_validator(mode="after")
    def _rows_match_headers(self) -> "SlideTableSpec":
        width = len(self.headers)
        for row in self.rows:
            if len(row) != width:
                raise ValueError(f"table row has {len(row)} cells but there are {width} headers")
        return self


class SlideChartSpec(BaseModel):
    type: PptxChartType
    title: str = Field(max_length=120)
    categories: list[str] = Field(min_length=1, max_length=50)
    series_name: str = "Series 1"
    values: list[float] = Field(min_length=1, max_length=50)

    @model_validator(mode="after")
    def _values_match_categories(self) -> "SlideChartSpec":
        if len(self.values) != len(self.categories):
            raise ValueError("chart values must have the same length as categories")
        return self


class DiagramStep(BaseModel):
    label: str = Field(max_length=120)


class SlideSpec(BaseModel):
    layout: SlideLayout = "title_content"
    title: str | None = Field(default=None, max_length=200)
    subtitle: str | None = Field(default=None, max_length=200)
    body: list[str] = Field(default_factory=list, max_length=20)  # bullet points or paragraphs
    notes: str | None = Field(default=None, max_length=4000)
    table: SlideTableSpec | None = None
    chart: SlideChartSpec | None = None
    diagram_steps: list[DiagramStep] = Field(default_factory=list, max_length=12)  # process/timeline/diagram
    left_column: list[str] = Field(default_factory=list, max_length=20)  # two_content/comparison
    right_column: list[str] = Field(default_factory=list, max_length=20)
    quote: str | None = Field(default=None, max_length=500)
    quote_author: str | None = Field(default=None, max_length=120)
    image_path: str | None = None  # a workspace-relative path to an already-available image (Phase 7 scope only)

    @model_validator(mode="after")
    def _layout_has_matching_content(self) -> "SlideSpec":
        needs = {
            "table": self.table is not None,
            "chart": self.chart is not None,
            "diagram": bool(self.diagram_steps),
            "process": bool(self.diagram_steps),
            "timeline": bool(self.diagram_steps),
            "two_content": bool(self.left_column or self.right_column),
            "comparison": bool(self.left_column or self.right_column),
            "quote": bool(self.quote),
        }
        if self.layout in needs and not needs[self.layout]:
            raise ValueError(f"layout '{self.layout}' requires its matching content field to be set")
        return self


class PresentationSpecification(BaseModel):
    title: str = Field(max_length=200)
    subtitle: str | None = Field(default=None, max_length=200)
    author: str | None = Field(default=None, max_length=120)
    theme: Theme = "professional"
    language: str = "en"
    slides: list[SlideSpec] = Field(min_length=1, max_length=100)
    output_filename: str | None = None


class PptxEditPlan(BaseModel):
    """Structured output for a conversational edit: the FULL replacement specification, not a diff -
    same approach as Document/Excel, for the same reason (small enough content, safer than patching slides)."""

    summary: str
    specification: PresentationSpecification


class GenerationResult(BaseModel):
    success: bool
    format: Literal["pptx"] = "pptx"
    workspace_id: str
    filename: str = ""
    message: str = ""


class ValidationIssue(BaseModel):
    problem: str


class ValidationResult(BaseModel):
    valid: bool
    issues: list[ValidationIssue] = Field(default_factory=list)


class PptxCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    requirements: list[str] = Field(default_factory=list)
    parameters: dict[str, str] = Field(default_factory=dict)


class PptxEditRequest(BaseModel):
    instruction: str = Field(min_length=1, max_length=4000)


class PptxOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    project_id: uuid.UUID
    title: str
    status: PptxStatus
    workspace_id: str
    version: int
    slide_count: int
    files: list[str] = Field(default_factory=list)
    created_at: datetime

    @classmethod
    def from_model(cls, p: Any, files: list[str]) -> "PptxOut":
        return cls(
            id=p.id, project_id=p.project_id, title=p.title, status=p.status, workspace_id=p.workspace_id,
            version=p.version, slide_count=p.slide_count, files=files, created_at=p.created_at,
        )


class PptxExportResult(BaseModel):
    success: bool
    filename: str | None = None
    size: int | None = None
    message: str = ""
