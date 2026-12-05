"""Real structural validation, not just an existence check: PDF header/trailer bytes, DOCX = a genuine
Office Open XML zip. No external tools, no code execution — just reading the bytes already on disk.
"""
from __future__ import annotations

import zipfile

from app.schemas.document import DocumentFormat, ValidationIssue, ValidationResult
from app.services.workspace import Workspace


def _validate_pdf(data: bytes) -> list[str]:
    problems = []
    if not data:
        return ["file is empty"]
    if not data.startswith(b"%PDF-"):
        problems.append("missing PDF header (%PDF-)")
    tail = data[-2048:]
    if b"%%EOF" not in tail:
        problems.append("missing PDF trailer (%%EOF); the file may be truncated")
    return problems


def _validate_docx(path) -> list[str]:
    if path.stat().st_size == 0:
        return ["file is empty"]
    if not zipfile.is_zipfile(path):
        return ["not a valid ZIP/OOXML container"]
    with zipfile.ZipFile(path) as zf:
        names = zf.namelist()
        if "word/document.xml" not in names:
            return ["missing word/document.xml; not a valid Word document"]
        if "[Content_Types].xml" not in names:
            return ["missing [Content_Types].xml; not a valid OOXML package"]
    return []


def validate(fmt: DocumentFormat, filename: str, ws: Workspace) -> ValidationResult:
    if not filename or not ws.exists(filename):
        return ValidationResult(valid=False, issues=[ValidationIssue(problem=f"{filename or '(no file)'} does not exist")])
    if not filename.endswith(f".{fmt}"):
        return ValidationResult(valid=False, issues=[ValidationIssue(problem=f"filename does not end in .{fmt}")])

    path = ws.resolve(filename)
    if fmt == "pdf":
        problems = _validate_pdf(path.read_bytes())
    else:
        problems = _validate_docx(path)
    return ValidationResult(valid=not problems, issues=[ValidationIssue(problem=p) for p in problems])
