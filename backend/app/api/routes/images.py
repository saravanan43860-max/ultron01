import uuid

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_provider, get_workspace_manager
from app.core.config import get_settings
from app.core.errors import NotFoundError, UltronError
from app.db.session import get_session
from app.providers import LLMProvider
from app.providers.base import ProviderError
from app.repositories.image_repo import ImageRepository
from app.repositories.project_repo import ProjectRepository
from app.schemas.image import ImageAssetOut, ImageEditRequest, ImageSpecification
from app.services.image_provider import build_image_provider
from app.services.image_validator import validate_image_bytes
from app.services.workspace import WorkspaceManager, WorkspaceSecurityError

router = APIRouter(prefix="/projects/{project_id}/images", tags=["images"])
_CATEGORY = "images"

_FORMAT_MEDIA_TYPE = {"png": "image/png", "jpeg": "image/jpeg", "webp": "image/webp"}


class _BadPath(UltronError):
    error_code = "INVALID_PATH"


async def _get_project_or_404(project_id: uuid.UUID, session: AsyncSession):
    project = await ProjectRepository(session).get(project_id)
    if project is None:
        raise NotFoundError("Project not found.")
    return project


async def _get_image_or_404(project_id: uuid.UUID, image_id: uuid.UUID, session: AsyncSession):
    a = await ImageRepository(session).get_for_project(project_id, image_id)
    if a is None:
        raise NotFoundError("Image not found.")
    return a


def _ws(workspaces: WorkspaceManager, project_id: uuid.UUID, workspace_id: str):
    settings = get_settings()
    return workspaces.open(project_id, workspace_id, category=_CATEGORY,
                            max_file_size=int(settings.image_max_file_size_mb * 1_000_000))


@router.get("", response_model=list[ImageAssetOut])
async def list_images(
    project_id: uuid.UUID, session: AsyncSession = Depends(get_session), workspaces: WorkspaceManager = Depends(get_workspace_manager)
):
    await _get_project_or_404(project_id, session)
    assets = await ImageRepository(session).list_for_project(project_id)
    return [ImageAssetOut.from_model(a, _ws(workspaces, project_id, a.workspace_id).list_files()) for a in assets]


@router.get("/{image_id}", response_model=ImageAssetOut)
async def get_image(
    project_id: uuid.UUID, image_id: uuid.UUID,
    session: AsyncSession = Depends(get_session), workspaces: WorkspaceManager = Depends(get_workspace_manager),
):
    await _get_project_or_404(project_id, session)
    a = await _get_image_or_404(project_id, image_id, session)
    return ImageAssetOut.from_model(a, _ws(workspaces, project_id, a.workspace_id).list_files())


@router.post("/{image_id}/validate")
async def validate_image(
    project_id: uuid.UUID, image_id: uuid.UUID,
    session: AsyncSession = Depends(get_session), workspaces: WorkspaceManager = Depends(get_workspace_manager),
) -> dict:
    """Re-validates every currently-generated file for this image asset, without calling the provider again."""
    await _get_project_or_404(project_id, session)
    a = await _get_image_or_404(project_id, image_id, session)
    ws = _ws(workspaces, project_id, a.workspace_id)
    settings = get_settings()
    results: dict[str, dict] = {}
    for filename in (a.last_result or {}).get("filenames", []):
        if not ws.exists(filename):
            results[filename] = {"valid": False, "issues": [{"problem": "file is missing from the workspace"}]}
            continue
        data = ws.resolve(filename).read_bytes()
        result, _fmt, _dims = validate_image_bytes(
            data, max_width=settings.image_max_width, max_height=settings.image_max_height,
            max_file_size_bytes=int(settings.image_max_file_size_mb * 1_000_000),
        )
        results[filename] = result.model_dump()
    return results


@router.post("/{image_id}/edit", response_model=ImageAssetOut)
async def edit_image(
    project_id: uuid.UUID, image_id: uuid.UUID, body: ImageEditRequest,
    session: AsyncSession = Depends(get_session), workspaces: WorkspaceManager = Depends(get_workspace_manager),
    provider: LLMProvider = Depends(get_provider),
):
    """Direct edit endpoint (outside chat). Chat-driven edits go through the orchestrator's image tool instead."""
    from app.agents.image_agent import ImageAgent, ImageAgentError

    await _get_project_or_404(project_id, session)
    a = await _get_image_or_404(project_id, image_id, session)
    ws = _ws(workspaces, project_id, a.workspace_id)
    settings = get_settings()

    try:
        image_provider = build_image_provider(settings)
    except ProviderError as exc:
        raise UltronError(exc.message) from exc

    try:
        agent = ImageAgent(provider, image_provider, max_width=settings.image_max_width, max_height=settings.image_max_height,
                            max_count=settings.image_max_count, max_file_size_mb=settings.image_max_file_size_mb)
        current_spec = ImageSpecification.model_validate(a.spec)
        try:
            new_spec = await agent.edit(body.instruction, current_spec)
        except ImageAgentError as exc:
            raise UltronError(exc.message) from exc
        if new_spec.operation == "generate":
            new_spec.operation = "edit"

        previous_filenames = (a.last_result or {}).get("filenames") or []
        if not previous_filenames or not ws.exists(previous_filenames[-1]):
            raise UltronError("The previous image file is no longer available to edit.")
        input_bytes = ws.resolve(previous_filenames[-1]).read_bytes()

        try:
            filenames, v = await agent.generate_and_validate(new_spec, ws, input_bytes=input_bytes)
        except ImageAgentError as exc:
            raise UltronError(exc.message) from exc
        if not v.valid:
            raise UltronError("The edited image(s) failed validation: " + "; ".join(i.problem for i in v.issues))
    finally:
        await image_provider.aclose()

    repo = ImageRepository(session)
    a = await repo.update_content(
        a, operation=new_spec.operation, prompt=new_spec.prompt, width=new_spec.width, height=new_spec.height,
        format=new_spec.output_format, spec=new_spec.model_dump(),
        status="ready", last_result={"filenames": previous_filenames + filenames}, bump_version=True,
    )
    return ImageAssetOut.from_model(a, ws.list_files())


@router.get("/{image_id}/export")
async def export_image(
    project_id: uuid.UUID, image_id: uuid.UUID,
    session: AsyncSession = Depends(get_session), workspaces: WorkspaceManager = Depends(get_workspace_manager),
):
    """Downloads the most recently generated file for this image asset."""
    await _get_project_or_404(project_id, session)
    a = await _get_image_or_404(project_id, image_id, session)
    ws = _ws(workspaces, project_id, a.workspace_id)
    filenames = (a.last_result or {}).get("filenames") or []
    if not filenames or not ws.exists(filenames[-1]):
        raise NotFoundError("No image file was found for this asset.")
    filename = filenames[-1]
    path = ws.resolve(filename)
    media_type = _FORMAT_MEDIA_TYPE.get(filename.rsplit(".", 1)[-1], "application/octet-stream")
    return FileResponse(path, filename=filename, media_type=media_type)


@router.get("/{image_id}/export/{filename}")
async def export_image_variant(
    project_id: uuid.UUID, image_id: uuid.UUID, filename: str,
    session: AsyncSession = Depends(get_session), workspaces: WorkspaceManager = Depends(get_workspace_manager),
):
    """Downloads one specific generated file (useful when an asset has multiple variations)."""
    await _get_project_or_404(project_id, session)
    a = await _get_image_or_404(project_id, image_id, session)
    ws = _ws(workspaces, project_id, a.workspace_id)
    if filename not in ((a.last_result or {}).get("filenames") or []):
        raise NotFoundError("That file is not part of this image asset.")
    try:
        path = ws.resolve(filename)
    except WorkspaceSecurityError as exc:
        raise _BadPath(str(exc)) from exc
    if not path.is_file():
        raise NotFoundError("File not found.")
    media_type = _FORMAT_MEDIA_TYPE.get(filename.rsplit(".", 1)[-1], "application/octet-stream")
    return FileResponse(path, filename=filename, media_type=media_type)
