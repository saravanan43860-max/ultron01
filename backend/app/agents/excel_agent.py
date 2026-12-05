"""Excel Agent: request -> ExcelSpecification (LLM, structured) -> render (openpyxl, LLM-free) -> validate.
Same content/render separation as the Website and Document Agents (Phase 6 spec section 25).
"""
from __future__ import annotations

import logging

from app.providers import ChatMessage, LLMProvider
from app.schemas.excel import ExcelEditPlan, ExcelSpecification, ValidationResult
from app.services.excel_generator import ALLOWED_FUNCTIONS, generate_xlsx
from app.services.excel_validator import validate
from app.services.workspace import Workspace, WorkspaceLimitError, WorkspaceSecurityError

log = logging.getLogger("ultron.excel_agent")

_SPEC_SYSTEM = """Turn the user's spreadsheet request into a structured ExcelSpecification by calling submit_excel_specification.
Organize real data into one or more worksheets (headers + rows). When the user asks for totals, averages, counts or other
calculations, write REAL Excel formulas as cell values (e.g. "=SUM(B2:B10)", "=AVERAGE(B2:B10)", "=IF(...)", "=SUMIF(...)",
"=COUNTIF(...)") - a formula must start with "=" and use standard Excel syntax; never describe a calculation in prose instead
of writing the formula. ONLY these functions are allowed: __FUNCTIONS__. External workbook references and any other
function are rejected. When the user asks for a chart, add an ExcelChartSpec with real cell ranges (e.g. categories_range
"A2:A13", values_range "B1:B13" including the header cell). When the user asks for a table or filter, set the `table` field
or `auto_filter`. Use only what the user actually asked for as data; do not invent numbers they didn't provide, except
placeholder/example rows explicitly requested (e.g. "a template with example rows")."""
_SPEC_SYSTEM = _SPEC_SYSTEM.replace("__FUNCTIONS__", ", ".join(sorted(ALLOWED_FUNCTIONS)))

_EDIT_SYSTEM = """You are editing an existing generated workbook. You are given its current structured specification and one
instruction. Call submit_excel_edit with the COMPLETE new specification (not a diff) - keep every sheet/row/formula the
instruction doesn't ask to change, and apply the requested change precisely (add/rename a sheet, add a column, change a
value, add a chart, etc.), writing real Excel formulas as described above, using ONLY these functions: __FUNCTIONS__."""
_EDIT_SYSTEM = _EDIT_SYSTEM.replace("__FUNCTIONS__", ", ".join(sorted(ALLOWED_FUNCTIONS)))


class ExcelAgentError(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code, self.message = code, message


class ExcelAgent:
    def __init__(self, provider: LLMProvider, *, max_sheets: int = 20, max_rows: int = 5000, max_columns: int = 50,
                 max_cells: int = 100_000) -> None:
        self.provider = provider
        self.max_sheets = max_sheets
        self.max_rows = max_rows
        self.max_columns = max_columns
        self.max_cells = max_cells

    async def derive_specification(self, *, title: str, requirements: list[str], parameters: dict[str, str]) -> ExcelSpecification:
        req_text = "; ".join(requirements) or "no specific requirements given"
        params_text = ", ".join(f"{k}={v}" for k, v in parameters.items())
        prompt = f"Spreadsheet request: {title}\nRequirements: {req_text}\nParameters: {params_text or 'none'}"
        return await self.provider.structured(
            system=_SPEC_SYSTEM, messages=[ChatMessage("user", prompt)],
            schema=ExcelSpecification, name="submit_excel_specification",
            description="Submit the structured Excel specification.",
        )

    def generate_and_validate(self, spec: ExcelSpecification, ws: Workspace) -> tuple[str, ValidationResult]:
        """Render the workbook and validate it. Raises ExcelAgentError only on a hard (non-content) failure."""
        result = generate_xlsx(
            spec, ws, max_sheets=self.max_sheets, max_rows=self.max_rows, max_columns=self.max_columns, max_cells=self.max_cells
        )
        if not result.success:
            raise ExcelAgentError("GENERATION_FAILED", result.message or "Excel generation failed.")
        return result.filename, validate(result.filename, ws, spec)

    async def edit(self, instruction: str, current_spec: ExcelSpecification) -> ExcelSpecification:
        prompt = f"Instruction: {instruction}\n\nCurrent specification (JSON):\n{current_spec.model_dump_json()}"
        try:
            plan = await self.provider.structured(
                system=_EDIT_SYSTEM, messages=[ChatMessage("user", prompt)],
                schema=ExcelEditPlan, name="submit_excel_edit", description="Submit the complete updated specification.",
            )
        except Exception as exc:  # noqa: BLE001 - provider errors are already normalised upstream
            raise ExcelAgentError("EDIT_FAILED", "Could not turn the instruction into a spreadsheet edit.") from exc
        return plan.specification
