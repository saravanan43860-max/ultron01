"""Document Agent schemas: a structured DocumentSpecification is the single source of truth both the PDF and
DOCX renderers consume, so document generation never depends on the LLM at render time (Phase 5 spec section 5/9).
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

DocumentFormat = Literal["pdf", "docx"]
DocumentStatus = Literal["draft", "generating", "validating", "ready", "failed"]
PageSize = Literal["A4", "Letter"]
Orientation = Literal["portrait", "landscape"]


class TableSpec(BaseModel):
    headers: list[str] = Field(min_length=1, max_length=12)
    rows: list[list[str]] = Field(default_factory=list, max_length=50)

    @model_validator(mode="after")
    def _rows_match_headers(self) -> "TableSpec":
        width = len(self.headers)
        for row in self.rows:
            if len(row) != width:
                raise ValueError(f"table row has {len(row)} cells but there are {width} headers")
        return self


class DocumentSection(BaseModel):
    heading: str | None = None
    level: int = Field(default=1, ge=1, le=3)
    paragraphs: list[str] = Field(default_factory=list)
    bullets: list[str] = Field(default_factory=list)
    numbered: list[str] = Field(default_factory=list)
    table: TableSpec | None = None
    quote: str | None = None
    code: str | None = None
    page_break_after: bool = False

    @model_validator(mode="after")
    def _has_content(self) -> "DocumentSection":
        if not any([self.heading, self.paragraphs, self.bullets, self.numbered, self.table, self.quote, self.code]):
            raise ValueError("a section must have a heading or at least one piece of content")
        return self


class DocumentSpecification(BaseModel):
    title: str = Field(max_length=200)
    subtitle: str | None = None
    description: str = ""
    document_type: str = "notes"  # notes, report, resume, documentation, article, letter, business
    author: str | None = None
    language: str = "en"
    page_size: PageSize = "A4"
    orientation: Orientation = "portrait"
    sections: list[DocumentSection] = Field(min_length=1, max_length=50)
    formats: list[DocumentFormat] = Field(default_factory=lambda: ["pdf"])
    output_filename: str | None = None  # base name, no extension; derived from title if absent

    @field_validator("sections")
    @classmethod
    def _bounded(cls, v: list[DocumentSection]) -> list[DocumentSection]:
        if len(v) > 50:
            raise ValueError("a document may have at most 50 sections")
        return v


class DocumentEditPlan(BaseModel):
    """Structured output for a conversational edit: the FULL replacement specification, not a diff, since
    document content is small enough that re-deriving the whole thing is simpler and safer than patching flowables."""

    summary: str
    specification: DocumentSpecification


class GenerationResult(BaseModel):
    success: bool
    format: DocumentFormat
    workspace_id: str
    filename: str = ""
    message: str = ""


class ValidationIssue(BaseModel):
    problem: str


class ValidationResult(BaseModel):
    valid: bool
    issues: list[ValidationIssue] = Field(default_factory=list)


class DocumentCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    requirements: list[str] = Field(default_factory=list)
    parameters: dict[str, str] = Field(default_factory=dict)


class DocumentEditRequest(BaseModel):
    instruction: str = Field(min_length=1, max_length=4000)


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    project_id: uuid.UUID
    title: str
    document_type: str
    status: DocumentStatus
    workspace_id: str
    version: int
    formats: list[str] = Field(default_factory=list)
    files: list[str] = Field(default_factory=list)
    created_at: datetime

    @classmethod
    def from_model(cls, d: Any, files: list[str]) -> "DocumentOut":
        return cls(
            id=d.id, project_id=d.project_id, title=d.title, document_type=d.document_type, status=d.status,
            workspace_id=d.workspace_id, version=d.version, formats=d.formats_generated or [], files=files,
            created_at=d.created_at,
        )


class DocumentExportResult(BaseModel):
    success: bool
    format: DocumentFormat | None = None
    filename: str | None = None
    size: int | None = None
    message: str = ""
