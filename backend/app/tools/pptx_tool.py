"""PowerPoint tool: the orchestrator's entry point into the PowerPoint Agent. Single format (pptx), so this
mirrors ExcelTool's structure: create vs edit, dispatched via the existing project_state mechanism.
"""
from __future__ import annotations

import logging
import uuid

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.agents.pptx_agent import PptxAgent, PptxAgentError
from app.repositories.pptx_repo import PptxRepository
from app.schemas.execution import Artifact, ToolResult
from app.schemas.pptx import PresentationSpecification
from app.schemas.understanding import PlannedTask
from app.services.pptx_generator import pin_filename
from app.services.workspace import WorkspaceLimitError, WorkspaceManager, WorkspaceSecurityError
from app.tools.base import Tool, ToolContext

log = logging.getLogger("ultron.pptx_tool")

_CATEGORY = "presentations"


def _is_edit(task: PlannedTask) -> bool:
    return task.parameters.get("action") == "modify"


class PptxTool(Tool):
    name = "generate_powerpoint"
    description = "PowerPoint presentation generation and conversational editing"
    kinds = ("pptx",)

    def __init__(self, workspaces: WorkspaceManager, session_factory: async_sessionmaker[AsyncSession],
                 *, max_file_size: int, max_slides: int) -> None:
        self.workspaces = workspaces
        self.session_factory = session_factory
        self.max_file_size = max_file_size
        self.max_slides = max_slides

    async def run(self, ctx: ToolContext) -> ToolResult:
        if ctx.provider is None:
            return ToolResult.fail("PROVIDER_NOT_CONFIGURED", "No AI provider is configured for PowerPoint generation.")
        agent = PptxAgent(ctx.provider, max_slides=self.max_slides)
        existing = (ctx.project_state or {}).get("pptx")

        if existing and _is_edit(ctx.task):
            return await self._edit(ctx, agent, existing)
        return await self._create(ctx, agent)

    async def _create(self, ctx: ToolContext, agent: PptxAgent) -> ToolResult:
        try:
            spec = await agent.derive_specification(title=ctx.task.title, requirements=ctx.task.requirements, parameters=ctx.task.parameters)
        except Exception as exc:  # noqa: BLE001 - keep a bad/absent provider response from crashing the task
            log.warning("Specification derivation failed: %s", exc)
            return ToolResult.fail("SPEC_FAILED", "Could not turn the request into a presentation specification.", retryable=True)

        ws = self.workspaces.create(ctx.project_id, category=_CATEGORY, max_file_size=self.max_file_size)
        try:
            filename, v = agent.generate_and_validate(spec, ws)
        except PptxAgentError as exc:
            return ToolResult.fail(exc.code, exc.message)
        except (WorkspaceSecurityError, WorkspaceLimitError) as exc:
            return ToolResult.fail("WORKSPACE_ERROR", str(exc))

        if not v.valid:
            return ToolResult.fail("PRESENTATION_INVALID", "The generated presentation failed validation: " + "; ".join(i.problem for i in v.issues))

        async with self.session_factory() as s:
            p = await PptxRepository(s).create(ctx.project_id, spec.title, ws.workspace_id, spec.model_dump(), len(spec.slides))
            await PptxRepository(s).update_status(p, "ready", {"filename": filename, "validation": v.model_dump()})
            presentation_id = str(p.id)

        return ToolResult.ok(
            summary=f"Presentation '{spec.title}' generated with {len(spec.slides)} slide(s).",
            data={"presentation_id": presentation_id, "workspace_id": ws.workspace_id, "filename": filename, "slide_count": len(spec.slides)},
            artifacts=[Artifact(kind="presentation", filename=filename)],
            state_patch={"pptx": {"presentation_id": presentation_id, "workspace_id": ws.workspace_id}},
        )

    async def _edit(self, ctx: ToolContext, agent: PptxAgent, existing: dict) -> ToolResult:
        ws = self.workspaces.open(ctx.project_id, existing["workspace_id"], category=_CATEGORY, max_file_size=self.max_file_size)
        async with self.session_factory() as s:
            p = await PptxRepository(s).get(uuid.UUID(existing["presentation_id"]))
            if p is None:
                return ToolResult.fail("PRESENTATION_NOT_FOUND", "The referenced presentation no longer exists.")
            current_spec = PresentationSpecification.model_validate(p.spec)
            current_filename = (p.last_result or {}).get("filename")

        try:
            new_spec = await agent.edit(" ".join([ctx.task.title, *ctx.task.requirements]).strip(), current_spec)
        except PptxAgentError as exc:
            return ToolResult.fail(exc.code, exc.message)
        if current_filename:
            new_spec = pin_filename(new_spec, current_filename)

        try:
            filename, v = agent.generate_and_validate(new_spec, ws)
        except PptxAgentError as exc:
            return ToolResult.fail(exc.code, exc.message)
        except (WorkspaceSecurityError, WorkspaceLimitError) as exc:
            return ToolResult.fail("WORKSPACE_ERROR", str(exc))
        if not v.valid:
            return ToolResult.fail("PRESENTATION_INVALID", "The edited presentation failed validation: " + "; ".join(i.problem for i in v.issues))

        async with self.session_factory() as s:
            p = await PptxRepository(s).get(uuid.UUID(existing["presentation_id"]))
            p = await PptxRepository(s).update_content(
                p, spec=new_spec.model_dump(), slide_count=len(new_spec.slides), status="ready",
                last_result={"filename": filename, "validation": v.model_dump()}, bump_version=True, title=new_spec.title,
            )
            version = p.version

        return ToolResult.ok(
            summary=f"Updated presentation '{new_spec.title}' (version {version}).",
            data={"presentation_id": existing["presentation_id"], "workspace_id": ws.workspace_id, "filename": filename,
                  "slide_count": len(new_spec.slides), "version": version},
            artifacts=[Artifact(kind="presentation", filename=filename)],
            state_patch={"pptx": existing},
        )
