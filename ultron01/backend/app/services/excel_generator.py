"""Renders an ExcelSpecification into a real .xlsx file with openpyxl. Deterministic and LLM-free. Formulas are
stored as plain formula strings (e.g. "=SUM(B2:B10)") - openpyxl never evaluates them, so nothing is executed on
the server (Phase 6 spec section 10/24). Runtime-configurable size limits (sheets/rows/columns/cells) are enforced
here, not just as static Pydantic bounds, so they can be tuned via settings without a schema change.
"""
from __future__ import annotations

import re

from app.schemas.excel import ExcelSpecification, GenerationResult, WorksheetSpec
from app.services.workspace import Workspace, WorkspaceLimitError, WorkspaceSecurityError


class ExcelLimitError(Exception):
    pass


class ExcelFormulaError(Exception):
    pass


# Formulas are stored, never evaluated, but a person will eventually OPEN the file in Excel. So beyond the "no server
# execution" guarantee, only a fixed allow-list of ordinary calculation/lookup/text/date functions is accepted, and
# DDE-style pipes, external-workbook references ("[...]") and network/exec functions are rejected outright.
ALLOWED_FUNCTIONS = frozenset({
    "SUM", "AVERAGE", "MIN", "MAX", "COUNT", "COUNTA", "COUNTBLANK", "IF", "IFERROR", "AND", "OR", "NOT",
    "SUMIF", "SUMIFS", "COUNTIF", "COUNTIFS", "AVERAGEIF", "AVERAGEIFS", "ROUND", "ROUNDUP", "ROUNDDOWN",
    "ABS", "MEDIAN", "PRODUCT", "MOD", "POWER", "SQRT", "INT", "LEN", "LEFT", "RIGHT", "MID", "UPPER", "LOWER",
    "TRIM", "CONCATENATE", "CONCAT", "TEXT", "VALUE", "TODAY", "NOW", "DATE", "YEAR", "MONTH", "DAY",
    "VLOOKUP", "HLOOKUP", "INDEX", "MATCH", "RANK", "LARGE", "SMALL",
})
_MAX_FORMULA_LENGTH = 1000
_STRING_LITERAL = re.compile(r'"(?:[^"]|"")*"')
_FUNCTION_CALL = re.compile(r"([A-Za-z_][A-Za-z0-9_.]*)\s*\(")


def validate_formula(formula: str) -> None:
    if len(formula) > _MAX_FORMULA_LENGTH:
        raise ExcelFormulaError(f"formula is longer than {_MAX_FORMULA_LENGTH} characters")
    body = _STRING_LITERAL.sub('""', formula)  # text inside quotes is data, not syntax
    if "[" in body or "|" in body:
        raise ExcelFormulaError("external workbook references and DDE-style formulas are not allowed")
    for name in _FUNCTION_CALL.findall(body):
        if name.upper() not in ALLOWED_FUNCTIONS:
            raise ExcelFormulaError(f"function {name.upper()} is not allowed")


def _slug(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or "workbook"


def _filename(spec: ExcelSpecification) -> str:
    return f"{_slug(spec.output_filename or spec.title)}.xlsx"


def pin_filename(spec: ExcelSpecification, filename: str) -> ExcelSpecification:
    """Keep an edited workbook's filename stable. Without this, an edit that changes the title would derive a new
    filename and leave the previous .xlsx orphaned in the workspace (export/validate would then pick an arbitrary one)."""
    stem = filename[: -len(".xlsx")] if filename.endswith(".xlsx") else filename
    return spec.model_copy(update={"output_filename": stem})


def _coerce_cell(value: str) -> str | int | float:
    """Formula strings and plain text pass through unchanged; numeric-looking strings become real numbers so
    Excel can sum/average/format them, exactly as if a person had typed the value into a cell."""
    if value.startswith("="):
        validate_formula(value)
        return value
    try:
        return int(value)
    except ValueError:
        pass
    try:
        return float(value)
    except ValueError:
        return value


def _safe_table_name(name: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_]", "_", name) or "Table"
    return f"T_{cleaned}" if cleaned[0].isdigit() else cleaned


def _check_limits(spec: ExcelSpecification, *, max_sheets: int, max_rows: int, max_columns: int, max_cells: int) -> None:
    if len(spec.sheets) > max_sheets:
        raise ExcelLimitError(f"the workbook has {len(spec.sheets)} sheets, exceeding the {max_sheets}-sheet limit")
    total_cells = 0
    for sheet in spec.sheets:
        width = max(len(sheet.headers), len(sheet.rows[0]) if sheet.rows else 0)
        if len(sheet.rows) > max_rows:
            raise ExcelLimitError(f"worksheet '{sheet.name}' has {len(sheet.rows)} rows, exceeding the {max_rows}-row limit")
        if width > max_columns:
            raise ExcelLimitError(f"worksheet '{sheet.name}' has {width} columns, exceeding the {max_columns}-column limit")
        total_cells += (len(sheet.rows) + (1 if sheet.headers else 0)) * width
    if total_cells > max_cells:
        raise ExcelLimitError(f"the workbook has approximately {total_cells} cells, exceeding the {max_cells}-cell limit")


def _write_sheet(wb, sheet: WorksheetSpec) -> None:
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter
    from openpyxl.utils.cell import column_index_from_string
    from openpyxl.worksheet.table import Table, TableStyleInfo

    ws = wb.create_sheet(title=sheet.name[:31])
    start_row = 1
    if sheet.headers:
        for col_idx, header in enumerate(sheet.headers, start=1):
            if header.startswith("="):
                validate_formula(header)
            cell = ws.cell(row=1, column=col_idx, value=header)
            if sheet.bold_header:
                cell.font = Font(bold=True, color="FFFFFF")
                cell.fill = PatternFill("solid", fgColor="2563EB")
        start_row = 2

    for r_offset, row in enumerate(sheet.rows):
        for c_idx, raw in enumerate(row, start=1):
            try:
                value = _coerce_cell(raw)
            except ExcelFormulaError as exc:
                raise ExcelFormulaError(
                    f"worksheet '{sheet.name}' cell {get_column_letter(c_idx)}{start_row + r_offset}: {exc}"
                ) from exc
            ws.cell(row=start_row + r_offset, column=c_idx, value=value)

    last_row = start_row + len(sheet.rows) - 1
    for col_letter, fmt in sheet.number_formats.items():
        col_idx = column_index_from_string(col_letter.upper())
        for r in range(start_row, max(start_row, last_row + 1)):
            ws.cell(row=r, column=col_idx).number_format = fmt

    for col_letter, width in sheet.column_widths.items():
        ws.column_dimensions[col_letter.upper()].width = width

    if sheet.freeze_panes:
        ws.freeze_panes = sheet.freeze_panes

    if sheet.auto_filter and sheet.headers:
        last_col = get_column_letter(len(sheet.headers))
        ws.auto_filter.ref = f"A1:{last_col}{max(last_row, 1)}"

    for rng in sheet.merged_ranges:
        ws.merge_cells(rng)

    if sheet.table:
        table = Table(displayName=_safe_table_name(sheet.table.name), ref=sheet.table.range)
        table.tableStyleInfo = TableStyleInfo(name=sheet.table.style, showRowStripes=True)
        ws.add_table(table)

    for chart_spec in sheet.charts:
        _add_chart(wb, ws, chart_spec)


def _add_chart(wb, ws, chart_spec) -> None:
    from openpyxl.chart import BarChart, LineChart, PieChart, Reference
    from openpyxl.utils import range_boundaries

    chart = {"bar": BarChart, "line": LineChart, "pie": PieChart}[chart_spec.type]()
    chart.title = chart_spec.title

    v_min_col, v_min_row, v_max_col, v_max_row = range_boundaries(chart_spec.values_range)
    values = Reference(ws, min_col=v_min_col, min_row=v_min_row, max_col=v_max_col, max_row=v_max_row)
    chart.add_data(values, titles_from_data=True)

    c_min_col, c_min_row, c_max_col, c_max_row = range_boundaries(chart_spec.categories_range)
    categories = Reference(ws, min_col=c_min_col, min_row=c_min_row, max_col=c_max_col, max_row=c_max_row)
    chart.set_categories(categories)

    ws.add_chart(chart, chart_spec.anchor)


def generate_xlsx(
    spec: ExcelSpecification, ws: Workspace, *, max_sheets: int = 20, max_rows: int = 5000, max_columns: int = 50,
    max_cells: int = 100_000,
) -> GenerationResult:
    try:
        _check_limits(spec, max_sheets=max_sheets, max_rows=max_rows, max_columns=max_columns, max_cells=max_cells)

        from openpyxl import Workbook

        wb = Workbook()
        wb.remove(wb.active)  # start empty; every sheet below is one we actually specified
        for sheet in spec.sheets:
            _write_sheet(wb, sheet)

        import io

        buffer = io.BytesIO()
        wb.save(buffer)

        filename = _filename(spec)
        ws.write_bytes(filename, buffer.getvalue())
        return GenerationResult(success=True, workspace_id=ws.workspace_id, filename=filename)
    except (ExcelLimitError, ExcelFormulaError) as exc:
        return GenerationResult(success=False, workspace_id=ws.workspace_id, message=str(exc))
    except (WorkspaceSecurityError, WorkspaceLimitError) as exc:
        return GenerationResult(success=False, workspace_id=ws.workspace_id, message=str(exc))
    except Exception as exc:  # noqa: BLE001 - a renderer failure must become a ToolResult, never a crash
        return GenerationResult(success=False, workspace_id=ws.workspace_id, message=f"Excel rendering failed: {exc}")
