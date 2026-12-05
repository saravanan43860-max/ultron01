"""Excel Agent schemas: a structured ExcelSpecification is the single source of truth the renderer consumes,
so workbook generation never depends on the LLM at render time (same principle as documents/websites).
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

ChartType = Literal["bar", "line", "pie"]
ExcelStatus = Literal["draft", "generating", "validating", "ready", "failed"]


class ExcelTableSpec(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    range: str = Field(min_length=3, max_length=30)  # e.g. "A1:D10"
    style: str = "TableStyleMedium9"


class ExcelChartSpec(BaseModel):
    type: ChartType
    title: str = Field(max_length=120)
    categories_range: str = Field(max_length=30)  # e.g. "A2:A13"
    values_range: str = Field(max_length=30)  # e.g. "B1:B13" (include the header cell for titles_from_data)
    anchor: str = "E2"


class WorksheetSpec(BaseModel):
    name: str = Field(min_length=1, max_length=31)  # Excel's own worksheet-name length limit
    headers: list[str] = Field(default_factory=list, max_length=50)
    rows: list[list[str]] = Field(default_factory=list, max_length=5000)
    column_widths: dict[str, float] = Field(default_factory=dict)
    number_formats: dict[str, str] = Field(default_factory=dict)  # column letter -> openpyxl format code
    freeze_panes: str | None = None  # e.g. "A2"
    auto_filter: bool = False
    bold_header: bool = True
    merged_ranges: list[str] = Field(default_factory=list)
    table: ExcelTableSpec | None = None
    charts: list[ExcelChartSpec] = Field(default_factory=list, max_length=10)

    @model_validator(mode="after")
    def _rows_are_rectangular(self) -> "WorksheetSpec":
        width = len(self.headers) if self.headers else (len(self.rows[0]) if self.rows else 0)
        for row in self.rows:
            if width and len(row) != width:
                raise ValueError(f"worksheet '{self.name}': row has {len(row)} cells, expected {width}")
        return self


class ExcelSpecification(BaseModel):
    title: str = Field(max_length=200)
    description: str = ""
    sheets: list[WorksheetSpec] = Field(min_length=1, max_length=20)
    output_filename: str | None = None

    @model_validator(mode="after")
    def _sheet_names_unique(self) -> "ExcelSpecification":
        names = [s.name[:31] for s in self.sheets]
        if len(names) != len(set(names)):
            raise ValueError("worksheet names must be unique (Excel truncates names to 31 characters)")
        return self


class ExcelEditPlan(BaseModel):
    """Structured output for a conversational edit: the FULL replacement specification, not a diff -
    same approach as the Document Agent, for the same reason (small enough content, safer than patching cells)."""

    summary: str
    specification: ExcelSpecification


class GenerationResult(BaseModel):
    success: bool
    format: Literal["xlsx"] = "xlsx"
    workspace_id: str
    filename: str = ""
    message: str = ""


class ValidationIssue(BaseModel):
    problem: str


class ValidationResult(BaseModel):
    valid: bool
    issues: list[ValidationIssue] = Field(default_factory=list)


class ExcelCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    requirements: list[str] = Field(default_factory=list)
    parameters: dict[str, str] = Field(default_factory=dict)


class ExcelEditRequest(BaseModel):
    instruction: str = Field(min_length=1, max_length=4000)


class ExcelOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    project_id: uuid.UUID
    title: str
    status: ExcelStatus
    workspace_id: str
    version: int
    sheet_names: list[str] = Field(default_factory=list)
    files: list[str] = Field(default_factory=list)
    created_at: datetime

    @classmethod
    def from_model(cls, e: Any, files: list[str]) -> "ExcelOut":
        return cls(
            id=e.id, project_id=e.project_id, title=e.title, status=e.status, workspace_id=e.workspace_id,
            version=e.version, sheet_names=e.sheet_names or [], files=files, created_at=e.created_at,
        )


class ExcelExportResult(BaseModel):
    success: bool
    filename: str | None = None
    size: int | None = None
    message: str = ""
