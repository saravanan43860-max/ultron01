"""Website tool: the orchestrator's entry point into the Website Agent. Handles both creation and, when the
project already has a website (tracked in project state), conversational editing of that same website.
"""
from __future__ import annotations

import logging
import uuid

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.agents.website_agent import WebsiteAgent, WebsiteAgentError
from app.repositories.website_repo import WebsiteRepository
from app.schemas.execution import Artifact, ToolResult
from app.schemas.website import WebsiteSpecification
from app.services.workspace import WorkspaceLimitError, WorkspaceManager, WorkspaceSecurityError
from app.tools.base import Tool, ToolContext

log = logging.getLogger("ultron.website_tool")

_EDIT_HINTS = ("change", "add", "update", "make it", "remove", "modify", "use a", "switch")


def _looks_like_edit(task) -> bool:
    haystack = " ".join([task.title, *task.requirements]).lower()
    return task.parameters.get("action") == "modify" or any(h in haystack for h in _EDIT_HINTS)


class WebsiteTool(Tool):
    name = "generate_website"
    description = "Website generation and conversational editing"
    kinds = ("website",)

    def __init__(self, workspaces: WorkspaceManager, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self.workspaces = workspaces
        self.session_factory = session_factory

    async def run(self, ctx: ToolContext) -> ToolResult:
        if ctx.provider is None:
            return ToolResult.fail("PROVIDER_NOT_CONFIGURED", "No AI provider is configured for website generation.")
        agent = WebsiteAgent(ctx.provider)  # timeouts/limits applied by the orchestrator's own wrapper

        existing = (ctx.project_state or {}).get("website")
        if existing and _looks_like_edit(ctx.task):
            return await self._edit(ctx, agent, existing)
        return await self._create(ctx, agent)

    async def _create(self, ctx: ToolContext, agent: WebsiteAgent) -> ToolResult:
        try:
            spec = await agent.derive_specification(
                title=ctx.task.title, requirements=ctx.task.requirements, parameters=ctx.task.parameters
            )
        except Exception as exc:  # noqa: BLE001 - provider errors are already normalised upstream; keep the task from crashing the run
            log.warning("Specification derivation failed: %s", exc)
            return ToolResult.fail("SPEC_FAILED", "Could not turn the request into a website specification.", retryable=True)

        ws = self.workspaces.create(ctx.project_id)
        try:
            project_type, outcome = await agent.generate_and_verify(spec, ws)
        except WebsiteAgentError as exc:
            return ToolResult.fail(exc.code, exc.message)
        except (WorkspaceSecurityError, WorkspaceLimitError) as exc:
            return ToolResult.fail("WORKSPACE_ERROR", str(exc))

        async with self.session_factory() as s:
            site = await WebsiteRepository(s).create(ctx.project_id, spec.project_name, project_type, ws.workspace_id, spec.model_dump())
            await WebsiteRepository(s).update_status(site, outcome.status, outcome.model_dump())
            website_id = str(site.id)

        files = ws.list_files()
        state_patch = {"website": {"website_id": website_id, "workspace_id": ws.workspace_id, "project_type": project_type}}
        if outcome.status == "ready":
            return ToolResult.ok(
                summary=f"Website '{spec.project_name}' generated as a {project_type} project with {len(files)} files.",
                data={"website_id": website_id, "workspace_id": ws.workspace_id, "project_type": project_type, "files": files,
                      "fix_attempts": len(outcome.fix_attempts)},
                artifacts=[Artifact(kind="website", filename=f) for f in files[:10]],
                state_patch=state_patch,
            )
        problems = "; ".join(i.problem for i in outcome.validation.issues) or (outcome.build.stderr or "unknown build error")
        return ToolResult.fail("WEBSITE_NOT_READY", f"The website could not be fully validated/built: {problems}", retryable=False)

    async def _edit(self, ctx: ToolContext, agent: WebsiteAgent, existing: dict) -> ToolResult:
        ws = self.workspaces.open(ctx.project_id, existing["workspace_id"])
        try:
            changed = await agent.edit(" ".join([ctx.task.title, *ctx.task.requirements]).strip(), ws, existing["project_type"])
        except WebsiteAgentError as exc:
            return ToolResult.fail(exc.code, exc.message)
        except (WorkspaceSecurityError, WorkspaceLimitError) as exc:
            return ToolResult.fail("WORKSPACE_ERROR", str(exc))

        from app.services.website_validator import validate  # local import avoids a cycle with generator at module load

        v = validate(existing["project_type"], ws)
        async with self.session_factory() as s:
            site = await WebsiteRepository(s).get(uuid.UUID(existing["website_id"]))
            if site is not None:
                await WebsiteRepository(s).update_status(site, "ready" if v.valid else "failed", v.model_dump())

        if not v.valid:
            problems = "; ".join(i.problem for i in v.issues)
            return ToolResult.fail("EDIT_INVALID", f"The edit produced invalid files: {problems}")
        return ToolResult.ok(
            summary=f"Updated {len(changed)} file(s) in the existing website.",
            data={"website_id": existing["website_id"], "workspace_id": existing["workspace_id"], "changed_files": changed},
            artifacts=[Artifact(kind="website", filename=f) for f in changed],
            state_patch={"website": existing},
        )
