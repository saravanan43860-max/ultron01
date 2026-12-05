"""Image tool: the orchestrator's entry point into the Image Agent. Registered for kinds=("image_generate",
"image_edit", "logo") - one tool, multiple kinds, same pattern as DocumentTool (pdf+docx) and matching the
pre-existing Phase 3 catalog's grouping of image_generate+logo under one conceptual capability.

Unlike Website/Document/Excel/PowerPoint, an "edit" here is NOT "regenerate the same artifact with a tweak" -
it genuinely needs the PREVIOUS image's bytes as input to a real edit/variation call. Per the Phase 8 spec, edits
are versioned (a new file each time), never silently overwriting the previous image.
"""
from __future__ import annotations

import logging
import uuid

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.agents.image_agent import ImageAgent, ImageAgentError
from app.providers.base import ProviderError
from app.repositories.image_repo import ImageRepository
from app.schemas.execution import Artifact, ToolResult
from app.schemas.image import ImageSpecification
from app.schemas.understanding import PlannedTask
from app.services.image_provider import build_image_provider
from app.services.workspace import WorkspaceLimitError, WorkspaceManager, WorkspaceSecurityError
from app.tools.base import Tool, ToolContext

log = logging.getLogger("ultron.image_tool")

_CATEGORY = "images"
_KIND_OPERATION = {"image_generate": "generate", "logo": "generate", "image_edit": "edit"}


def _is_edit(task: PlannedTask) -> bool:
    return task.parameters.get("action") == "modify" or task.kind == "image_edit"


class ImageTool(Tool):
    name = "generate_image"
    description = "Image generation, editing and variations via a configured image provider"
    kinds = ("image_generate", "image_edit", "logo")

    def __init__(self, workspaces: WorkspaceManager, session_factory: async_sessionmaker[AsyncSession], settings,
                 *, max_file_size: int, max_width: int, max_height: int, max_count: int, max_file_size_mb: float) -> None:
        self.workspaces = workspaces
        self.session_factory = session_factory
        self.settings = settings  # held, not consumed here: the image provider is built lazily per run() call,
        # so a missing/invalid IMAGE_PROVIDER is a per-task ToolResult failure, never a registry-construction crash.
        self.max_file_size = max_file_size
        self.max_width = max_width
        self.max_height = max_height
        self.max_count = max_count
        self.max_file_size_mb = max_file_size_mb

    async def run(self, ctx: ToolContext) -> ToolResult:
        if ctx.provider is None:
            return ToolResult.fail("PROVIDER_NOT_CONFIGURED", "No AI provider is configured for understanding image requests.")
        try:
            image_provider = build_image_provider(self.settings)
        except ProviderError as exc:
            return ToolResult.fail(exc.code, exc.message, retryable=exc.retryable)

        agent = ImageAgent(ctx.provider, image_provider, max_width=self.max_width, max_height=self.max_height,
                            max_count=self.max_count, max_file_size_mb=self.max_file_size_mb)
        existing = (ctx.project_state or {}).get("image")

        try:
            if existing and _is_edit(ctx.task):
                return await self._edit(ctx, agent, existing)
            return await self._create(ctx, agent)
        finally:
            await image_provider.aclose()

    async def _create(self, ctx: ToolContext, agent: ImageAgent) -> ToolResult:
        default_op = _KIND_OPERATION.get(ctx.task.kind, "generate")
        try:
            spec = await agent.derive_specification(
                title=ctx.task.title, requirements=ctx.task.requirements, parameters=ctx.task.parameters,
                default_operation=default_op,
            )
        except Exception as exc:  # noqa: BLE001 - keep a bad/absent provider response from crashing the task
            log.warning("Specification derivation failed: %s", exc)
            return ToolResult.fail("SPEC_FAILED", "Could not turn the request into an image specification.", retryable=True)

        if spec.operation != "generate":
            return ToolResult.fail("MISSING_INPUT_IMAGE", f"'{spec.operation}' requires an existing image to work from; create one first.")

        ws = self.workspaces.create(ctx.project_id, category=_CATEGORY, max_file_size=self.max_file_size)
        try:
            filenames, v = await agent.generate_and_validate(spec, ws)
        except ImageAgentError as exc:
            return ToolResult.fail(exc.code, exc.message)
        if not v.valid:
            return ToolResult.fail("IMAGE_INVALID", "The generated image(s) failed validation: " + "; ".join(i.problem for i in v.issues))

        async with self.session_factory() as s:
            asset = await ImageRepository(s).create(ctx.project_id, spec.operation, spec.prompt, ws.workspace_id, spec.model_dump())
            await ImageRepository(s).update_content(
                asset, operation=spec.operation, prompt=spec.prompt, width=spec.width, height=spec.height,
                format=spec.output_format, spec=spec.model_dump(), status="ready",
                last_result={"filenames": filenames, "validation": v.model_dump()},
            )
            image_id = str(asset.id)

        return ToolResult.ok(
            summary=f"Generated {len(filenames)} image(s) for '{spec.prompt[:60]}'.",
            data={"image_id": image_id, "workspace_id": ws.workspace_id, "filenames": filenames,
                  "width": spec.width, "height": spec.height},
            artifacts=[Artifact(kind="image", filename=f) for f in filenames],
            state_patch={"image": {"image_id": image_id, "workspace_id": ws.workspace_id}},
        )

    async def _edit(self, ctx: ToolContext, agent: ImageAgent, existing: dict) -> ToolResult:
        ws = self.workspaces.open(ctx.project_id, existing["workspace_id"], category=_CATEGORY, max_file_size=self.max_file_size)
        async with self.session_factory() as s:
            asset = await ImageRepository(s).get(uuid.UUID(existing["image_id"]))
            if asset is None:
                return ToolResult.fail("IMAGE_NOT_FOUND", "The referenced image no longer exists.")
            current_spec = ImageSpecification.model_validate(asset.spec)
            previous_filenames = (asset.last_result or {}).get("filenames") or []

        if not previous_filenames or not ws.exists(previous_filenames[-1]):
            return ToolResult.fail("IMAGE_NOT_FOUND", "The previous image file is no longer available to edit.")
        input_bytes = ws.resolve(previous_filenames[-1]).read_bytes()

        instruction = " ".join([ctx.task.title, *ctx.task.requirements]).strip()
        default_op = "edit" if ctx.task.kind == "image_edit" else "variation"
        try:
            new_spec = await agent.edit(f"{instruction} (operation: {default_op} unless the instruction says otherwise)", current_spec)
        except ImageAgentError as exc:
            return ToolResult.fail(exc.code, exc.message)
        if new_spec.operation == "generate":
            new_spec.operation = default_op  # an edit/variation turn must not silently fall back to a brand-new image

        try:
            filenames, v = await agent.generate_and_validate(new_spec, ws, input_bytes=input_bytes)
        except ImageAgentError as exc:
            return ToolResult.fail(exc.code, exc.message)
        if not v.valid:
            return ToolResult.fail("IMAGE_INVALID", "The edited image(s) failed validation: " + "; ".join(i.problem for i in v.issues))

        async with self.session_factory() as s:
            asset = await ImageRepository(s).get(uuid.UUID(existing["image_id"]))
            asset = await ImageRepository(s).update_content(
                asset, operation=new_spec.operation, prompt=new_spec.prompt, width=new_spec.width, height=new_spec.height,
                format=new_spec.output_format, spec=new_spec.model_dump(), status="ready",
                last_result={"filenames": previous_filenames + filenames, "validation": v.model_dump()}, bump_version=True,
            )
            version = asset.version

        return ToolResult.ok(
            summary=f"{new_spec.operation.capitalize()}d image '{existing['image_id']}' (version {version}).",
            data={"image_id": existing["image_id"], "workspace_id": ws.workspace_id, "filenames": filenames, "version": version},
            artifacts=[Artifact(kind="image", filename=f) for f in filenames],
            state_patch={"image": existing},
        )
