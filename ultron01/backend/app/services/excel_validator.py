"""Real structural validation, not just an existence check: the workbook must actually open with openpyxl,
contain every expected worksheet with matching headers, and have any requested table/chart genuinely present.
"""
from __future__ import annotations

from app.schemas.excel import ExcelSpecification, ValidationIssue, ValidationResult
from app.services.workspace import Workspace


def validate(filename: str, ws: Workspace, spec: ExcelSpecification) -> ValidationResult:
    if not filename or not ws.exists(filename):
        return ValidationResult(valid=False, issues=[ValidationIssue(problem=f"{filename or '(no file)'} does not exist")])
    if not filename.endswith(".xlsx"):
        return ValidationResult(valid=False, issues=[ValidationIssue(problem="filename does not end in .xlsx")])

    path = ws.resolve(filename)
    if path.stat().st_size == 0:
        return ValidationResult(valid=False, issues=[ValidationIssue(problem="file is empty")])

    try:
        import openpyxl

        wb = openpyxl.load_workbook(path)
    except Exception as exc:  # noqa: BLE001 - any corruption/format problem becomes a validation issue, not a crash
        return ValidationResult(valid=False, issues=[ValidationIssue(problem=f"workbook could not be opened: {exc}")])

    issues: list[ValidationIssue] = []
    sheet_names = set(wb.sheetnames)
    for sheet in spec.sheets:
        expected_name = sheet.name[:31]
        if expected_name not in sheet_names:
            issues.append(ValidationIssue(problem=f"missing worksheet '{expected_name}'"))
            continue
        actual = wb[expected_name]
        if sheet.headers:
            first_row = [c.value for c in next(actual.iter_rows(min_row=1, max_row=1), ())][: len(sheet.headers)]
            if first_row != sheet.headers:
                issues.append(ValidationIssue(problem=f"worksheet '{expected_name}' headers do not match the specification"))
        if sheet.table and not actual.tables:
            issues.append(ValidationIssue(problem=f"worksheet '{expected_name}' is missing its expected table"))
        if sheet.charts and not getattr(actual, "_charts", []):
            issues.append(ValidationIssue(problem=f"worksheet '{expected_name}' is missing its expected chart(s)"))

    return ValidationResult(valid=not issues, issues=issues)
