"""Document tool: the orchestrator's entry point into the Document Agent. One instance handles BOTH the "pdf"
and "docx" task kinds (registered for kinds=("pdf","docx")), since both formats render from the same
DocumentSpecification — this is what lets "create both PDF and DOCX" (two tasks, one per kind, in one run) end up
as one Document with two files rather than two unrelated documents.
"""
from __future__ import annotations

import logging
import uuid

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.agents.document_agent import DocumentAgent, DocumentAgentError
from app.repositories.document_repo import DocumentRepository
from app.schemas.document import DocumentSpecification
from app.schemas.execution import Artifact, ToolResult
from app.schemas.understanding import PlannedTask
from app.services.workspace import WorkspaceLimitError, WorkspaceManager, WorkspaceSecurityError
from app.tools.base import Tool, ToolContext

log = logging.getLogger("ultron.document_tool")

_CATEGORY = "documents"


def _is_edit(task: PlannedTask) -> bool:
    return task.parameters.get("action") == "modify"


class DocumentTool(Tool):
    name = "generate_document"
    description = "PDF and DOCX document generation and conversational editing"
    kinds = ("pdf", "docx")

    def __init__(self, workspaces: WorkspaceManager, session_factory: async_sessionmaker[AsyncSession],
                 *, max_file_size: int, max_sections: int, max_table_rows: int, max_table_cols: int) -> None:
        self.workspaces = workspaces
        self.session_factory = session_factory
        self.max_file_size = max_file_size
        self.max_sections = max_sections
        self.max_table_rows = max_table_rows
        self.max_table_cols = max_table_cols

    async def run(self, ctx: ToolContext) -> ToolResult:
        if ctx.provider is None:
            return ToolResult.fail("PROVIDER_NOT_CONFIGURED", "No AI provider is configured for document generation.")
        fmt = ctx.task.kind  # "pdf" or "docx"
        agent = DocumentAgent(
            ctx.provider, max_sections=self.max_sections, max_table_rows=self.max_table_rows, max_table_cols=self.max_table_cols
        )
        existing = (ctx.project_state or {}).get("document")

        if existing and _is_edit(ctx.task):
            return await self._edit(ctx, agent, existing, fmt)
        if existing:
            return await self._add_format(ctx, agent, existing, fmt)
        return await self._create(ctx, agent, fmt)

    async def _create(self, ctx: ToolContext, agent: DocumentAgent, fmt: str) -> ToolResult:
        try:
            spec = await agent.derive_specification(
                title=ctx.task.title, requirements=ctx.task.requirements, parameters=ctx.task.parameters, requested_format=fmt
            )
        except Exception as exc:  # noqa: BLE001 - keep a bad/absent provider response from crashing the task
            log.warning("Specification derivation failed: %s", exc)
            return ToolResult.fail("SPEC_FAILED", "Could not turn the request into a document specification.", retryable=True)

        ws = self.workspaces.create(ctx.project_id, category=_CATEGORY, max_file_size=self.max_file_size)
        try:
            filename, v = agent.generate_and_validate(spec, fmt, ws)
        except DocumentAgentError as exc:
            return ToolResult.fail(exc.code, exc.message)
        except (WorkspaceSecurityError, WorkspaceLimitError) as exc:
            return ToolResult.fail("WORKSPACE_ERROR", str(exc))

        if not v.valid:
            problems = "; ".join(i.problem for i in v.issues)
            return ToolResult.fail("DOCUMENT_INVALID", f"The generated {fmt.upper()} failed validation: {problems}")

        async with self.session_factory() as s:
            doc = await DocumentRepository(s).create(ctx.project_id, spec.title, spec.document_type, ws.workspace_id, spec.model_dump())
            await DocumentRepository(s).update_content(
                doc, spec=spec.model_dump(), formats_generated=[fmt], status="ready",
                last_result={"filename": filename, "validation": v.model_dump()},
            )
            document_id = str(doc.id)

        state_patch = {"document": {"document_id": document_id, "workspace_id": ws.workspace_id, "formats": [fmt]}}
        return ToolResult.ok(
            summary=f"{fmt.upper()} document '{spec.title}' generated ({len(spec.sections)} section(s)).",
            data={"document_id": document_id, "workspace_id": ws.workspace_id, "format": fmt, "filename": filename},
            artifacts=[Artifact(kind="document", filename=filename)],
            state_patch=state_patch,
        )

    async def _add_format(self, ctx: ToolContext, agent: DocumentAgent, existing: dict, fmt: str) -> ToolResult:
        """A second (or repeated) format request for a document that already exists: render the CURRENT stored
        specification into this format — content stays in sync because there is only ever one specification."""
        ws = self.workspaces.open(ctx.project_id, existing["workspace_id"], category=_CATEGORY, max_file_size=self.max_file_size)
        async with self.session_factory() as s:
            repo = DocumentRepository(s)
            doc = await repo.get(uuid.UUID(existing["document_id"]))
            if doc is None:
                return ToolResult.fail("DOCUMENT_NOT_FOUND", "The referenced document no longer exists.")
            spec = DocumentSpecification.model_validate(doc.spec)

        try:
            filename, v = agent.generate_and_validate(spec, fmt, ws)
        except DocumentAgentError as exc:
            return ToolResult.fail(exc.code, exc.message)
        except (WorkspaceSecurityError, WorkspaceLimitError) as exc:
            return ToolResult.fail("WORKSPACE_ERROR", str(exc))
        if not v.valid:
            return ToolResult.fail("DOCUMENT_INVALID", f"The generated {fmt.upper()} failed validation: " + "; ".join(i.problem for i in v.issues))

        formats = sorted(set(existing.get("formats", [])) | {fmt})
        async with self.session_factory() as s:
            doc = await DocumentRepository(s).get(uuid.UUID(existing["document_id"]))
            await DocumentRepository(s).update_content(
                doc, spec=spec.model_dump(), formats_generated=formats, status="ready",
                last_result={"filename": filename, "validation": v.model_dump()},
            )

        state_patch = {"document": {**existing, "formats": formats}}
        return ToolResult.ok(
            summary=f"Exported the existing document '{spec.title}' as {fmt.upper()}.",
            data={"document_id": existing["document_id"], "workspace_id": ws.workspace_id, "format": fmt, "filename": filename},
            artifacts=[Artifact(kind="document", filename=filename)],
            state_patch=state_patch,
        )

    async def _edit(self, ctx: ToolContext, agent: DocumentAgent, existing: dict, fmt: str) -> ToolResult:
        ws = self.workspaces.open(ctx.project_id, existing["workspace_id"], category=_CATEGORY, max_file_size=self.max_file_size)
        async with self.session_factory() as s:
            doc = await DocumentRepository(s).get(uuid.UUID(existing["document_id"]))
            if doc is None:
                return ToolResult.fail("DOCUMENT_NOT_FOUND", "The referenced document no longer exists.")
            current_spec = DocumentSpecification.model_validate(doc.spec)

        try:
            new_spec = await agent.edit(" ".join([ctx.task.title, *ctx.task.requirements]).strip(), current_spec)
        except DocumentAgentError as exc:
            return ToolResult.fail(exc.code, exc.message)

        formats_to_render = existing.get("formats") or [fmt]
        results = {}
        for f in formats_to_render:
            try:
                filename, v = agent.generate_and_validate(new_spec, f, ws)
            except DocumentAgentError as exc:
                return ToolResult.fail(exc.code, exc.message)
            except (WorkspaceSecurityError, WorkspaceLimitError) as exc:
                return ToolResult.fail("WORKSPACE_ERROR", str(exc))
            if not v.valid:
                return ToolResult.fail("DOCUMENT_INVALID", f"The edited {f.upper()} failed validation: " + "; ".join(i.problem for i in v.issues))
            results[f] = filename

        async with self.session_factory() as s:
            doc = await DocumentRepository(s).get(uuid.UUID(existing["document_id"]))
            await DocumentRepository(s).update_content(
                doc, spec=new_spec.model_dump(), formats_generated=formats_to_render, status="ready",
                last_result={"filenames": results}, bump_version=True,
                title=new_spec.title, document_type=new_spec.document_type,
            )
            version = doc.version

        state_patch = {"document": {**existing, "formats": formats_to_render}}
        return ToolResult.ok(
            summary=f"Updated document '{new_spec.title}' (version {version}).",
            data={"document_id": existing["document_id"], "workspace_id": ws.workspace_id, "filenames": results, "version": version},
            artifacts=[Artifact(kind="document", filename=f) for f in results.values()],
            state_patch=state_patch,
        )
