"""Static, cheap validation: no dependency install, no code execution. Runs before and after every fix attempt."""
from __future__ import annotations

import json

from app.schemas.website import ValidationIssue, ValidationResult, WebsiteProjectType
from app.services.workspace import Workspace

_REQUIRED = {
    "static": ["index.html", "styles.css", "script.js"],
    "react": ["package.json", "index.html", "src/main.jsx", "src/App.jsx"],
    "nextjs": ["package.json", "app/layout.tsx", "app/page.tsx"],
}


def _check_html(text: str) -> str | None:
    if "<html" not in text.lower():
        return "missing <html> element"
    if text.count("<") == 0:
        return "does not look like HTML"
    return None


def _check_json(text: str) -> str | None:
    try:
        json.loads(text)
    except ValueError as exc:
        return f"invalid JSON: {exc}"
    return None


def validate(project_type: WebsiteProjectType, ws: Workspace) -> ValidationResult:
    issues: list[ValidationIssue] = []
    for required in _REQUIRED[project_type]:
        if not ws.exists(required):
            issues.append(ValidationIssue(path=required, problem="required file is missing"))

    for path in ws.list_files():
        try:
            text = ws.read_text(path)
        except (UnicodeDecodeError, OSError):
            continue  # binary/asset files are not text-validated
        if not text.strip():
            issues.append(ValidationIssue(path=path, problem="file is empty"))
            continue
        if path.endswith((".html", ".htm")):
            problem = _check_html(text)
        elif path.endswith(".json"):
            problem = _check_json(text)
        else:
            problem = None
        if problem:
            issues.append(ValidationIssue(path=path, problem=problem))

    return ValidationResult(valid=not issues, issues=issues)
