"""Real structural validation: the file must actually reopen with python-pptx, have the expected slide count,
and any slide that specified a table/chart must genuinely contain one. Never just "the file exists".
"""
from __future__ import annotations

from app.schemas.pptx import PresentationSpecification, ValidationIssue, ValidationResult
from app.services.workspace import Workspace


def _slide_has_chart(slide) -> bool:
    return any(shape.has_chart for shape in slide.shapes if hasattr(shape, "has_chart") and shape.has_chart)


def _slide_has_table(slide) -> bool:
    return any(shape.has_table for shape in slide.shapes if hasattr(shape, "has_table") and shape.has_table)


def validate(filename: str, ws: Workspace, spec: PresentationSpecification) -> ValidationResult:
    if not filename or not ws.exists(filename):
        return ValidationResult(valid=False, issues=[ValidationIssue(problem=f"{filename or '(no file)'} does not exist")])
    if not filename.endswith(".pptx"):
        return ValidationResult(valid=False, issues=[ValidationIssue(problem="filename does not end in .pptx")])

    path = ws.resolve(filename)
    if path.stat().st_size == 0:
        return ValidationResult(valid=False, issues=[ValidationIssue(problem="file is empty")])

    try:
        from pptx import Presentation as PptxDocument

        prs = PptxDocument(str(path))
    except Exception as exc:  # noqa: BLE001 - any corruption/format problem becomes a validation issue, not a crash
        return ValidationResult(valid=False, issues=[ValidationIssue(problem=f"presentation could not be opened: {exc}")])

    issues: list[ValidationIssue] = []
    slides = list(prs.slides)
    if len(slides) != len(spec.slides):
        issues.append(ValidationIssue(problem=f"expected {len(spec.slides)} slide(s), found {len(slides)}"))

    for i, (slide, slide_spec) in enumerate(zip(slides, spec.slides), start=1):
        if slide_spec.table and not _slide_has_table(slide):
            issues.append(ValidationIssue(problem=f"slide {i} is missing its expected table"))
        if slide_spec.chart and not _slide_has_chart(slide):
            issues.append(ValidationIssue(problem=f"slide {i} is missing its expected chart"))
        if slide_spec.title:
            texts = " ".join(shape.text_frame.text for shape in slide.shapes if shape.has_text_frame)
            if slide_spec.title not in texts:
                issues.append(ValidationIssue(problem=f"slide {i} is missing its expected title text"))

    return ValidationResult(valid=not issues, issues=issues)
