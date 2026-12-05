"""Excel tool: the orchestrator's entry point into the Excel Agent. Single format (xlsx), so this is simpler than
DocumentTool - just create vs edit, dispatched via the existing project_state mechanism.
"""
from __future__ import annotations

import logging
import uuid

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.agents.excel_agent import ExcelAgent, ExcelAgentError
from app.repositories.excel_repo import ExcelRepository
from app.schemas.excel import ExcelSpecification
from app.schemas.execution import Artifact, ToolResult
from app.schemas.understanding import PlannedTask
from app.services.excel_generator import pin_filename
from app.services.workspace import WorkspaceLimitError, WorkspaceManager, WorkspaceSecurityError
from app.tools.base import Tool, ToolContext

log = logging.getLogger("ultron.excel_tool")

_CATEGORY = "excel"


def _is_edit(task: PlannedTask) -> bool:
    return task.parameters.get("action") == "modify"


class ExcelTool(Tool):
    name = "generate_excel"
    description = "Excel workbook generation and conversational editing"
    kinds = ("xlsx",)

    def __init__(self, workspaces: WorkspaceManager, session_factory: async_sessionmaker[AsyncSession],
                 *, max_file_size: int, max_sheets: int, max_rows: int, max_columns: int, max_cells: int) -> None:
        self.workspaces = workspaces
        self.session_factory = session_factory
        self.max_file_size = max_file_size
        self.max_sheets = max_sheets
        self.max_rows = max_rows
        self.max_columns = max_columns
        self.max_cells = max_cells

    async def run(self, ctx: ToolContext) -> ToolResult:
        if ctx.provider is None:
            return ToolResult.fail("PROVIDER_NOT_CONFIGURED", "No AI provider is configured for Excel generation.")
        agent = ExcelAgent(
            ctx.provider, max_sheets=self.max_sheets, max_rows=self.max_rows, max_columns=self.max_columns, max_cells=self.max_cells
        )
        existing = (ctx.project_state or {}).get("excel")

        if existing and _is_edit(ctx.task):
            return await self._edit(ctx, agent, existing)
        return await self._create(ctx, agent)

    async def _create(self, ctx: ToolContext, agent: ExcelAgent) -> ToolResult:
        try:
            spec = await agent.derive_specification(title=ctx.task.title, requirements=ctx.task.requirements, parameters=ctx.task.parameters)
        except Exception as exc:  # noqa: BLE001 - keep a bad/absent provider response from crashing the task
            log.warning("Specification derivation failed: %s", exc)
            return ToolResult.fail("SPEC_FAILED", "Could not turn the request into a spreadsheet specification.", retryable=True)

        ws = self.workspaces.create(ctx.project_id, category=_CATEGORY, max_file_size=self.max_file_size)
        try:
            filename, v = agent.generate_and_validate(spec, ws)
        except ExcelAgentError as exc:
            return ToolResult.fail(exc.code, exc.message)
        except (WorkspaceSecurityError, WorkspaceLimitError) as exc:
            return ToolResult.fail("WORKSPACE_ERROR", str(exc))

        if not v.valid:
            return ToolResult.fail("WORKBOOK_INVALID", "The generated workbook failed validation: " + "; ".join(i.problem for i in v.issues))

        sheet_names = [s.name[:31] for s in spec.sheets]
        async with self.session_factory() as s:
            wb = await ExcelRepository(s).create(ctx.project_id, spec.title, ws.workspace_id, spec.model_dump(), sheet_names)
            await ExcelRepository(s).update_status(wb, "ready", {"filename": filename, "validation": v.model_dump()})
            workbook_id = str(wb.id)

        return ToolResult.ok(
            summary=f"Excel workbook '{spec.title}' generated with {len(spec.sheets)} sheet(s).",
            data={"workbook_id": workbook_id, "workspace_id": ws.workspace_id, "filename": filename, "sheet_names": sheet_names},
            artifacts=[Artifact(kind="excel", filename=filename)],
            state_patch={"excel": {"workbook_id": workbook_id, "workspace_id": ws.workspace_id}},
        )

    async def _edit(self, ctx: ToolContext, agent: ExcelAgent, existing: dict) -> ToolResult:
        ws = self.workspaces.open(ctx.project_id, existing["workspace_id"], category=_CATEGORY, max_file_size=self.max_file_size)
        async with self.session_factory() as s:
            wb = await ExcelRepository(s).get(uuid.UUID(existing["workbook_id"]))
            if wb is None:
                return ToolResult.fail("WORKBOOK_NOT_FOUND", "The referenced workbook no longer exists.")
            current_spec = ExcelSpecification.model_validate(wb.spec)
            current_filename = (wb.last_result or {}).get("filename")

        try:
            new_spec = await agent.edit(" ".join([ctx.task.title, *ctx.task.requirements]).strip(), current_spec)
        except ExcelAgentError as exc:
            return ToolResult.fail(exc.code, exc.message)
        if current_filename:
            new_spec = pin_filename(new_spec, current_filename)

        try:
            filename, v = agent.generate_and_validate(new_spec, ws)
        except ExcelAgentError as exc:
            return ToolResult.fail(exc.code, exc.message)
        except (WorkspaceSecurityError, WorkspaceLimitError) as exc:
            return ToolResult.fail("WORKSPACE_ERROR", str(exc))
        if not v.valid:
            return ToolResult.fail("WORKBOOK_INVALID", "The edited workbook failed validation: " + "; ".join(i.problem for i in v.issues))

        sheet_names = [s.name[:31] for s in new_spec.sheets]
        async with self.session_factory() as s:
            wb = await ExcelRepository(s).get(uuid.UUID(existing["workbook_id"]))
            wb = await ExcelRepository(s).update_content(
                wb, spec=new_spec.model_dump(), sheet_names=sheet_names, status="ready",
                last_result={"filename": filename, "validation": v.model_dump()}, bump_version=True, title=new_spec.title,
            )
            version = wb.version

        return ToolResult.ok(
            summary=f"Updated workbook '{new_spec.title}' (version {version}).",
            data={"workbook_id": existing["workbook_id"], "workspace_id": ws.workspace_id, "filename": filename,
                  "sheet_names": sheet_names, "version": version},
            artifacts=[Artifact(kind="excel", filename=filename)],
            state_patch={"excel": existing},
        )
