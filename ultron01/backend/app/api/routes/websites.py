import uuid

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_provider, get_settings_dep, get_workspace_manager
from app.core.errors import NotFoundError, UltronError
from app.db.session import get_session
from app.providers import LLMProvider
from app.repositories.project_repo import ProjectRepository
from app.repositories.website_repo import WebsiteRepository
from app.schemas.website import (
    ExportResult,
    PreviewResult,
    WebsiteCreate,
    WebsiteEditRequest,
    WebsiteOut,
)
from app.services.preview import PreviewService
from app.services.website_validator import validate
from app.services.workspace import WorkspaceManager, WorkspaceSecurityError

router = APIRouter(prefix="/projects/{project_id}/websites", tags=["websites"])


class _BadPath(UltronError):
    error_code = "INVALID_PATH"


async def _get_project_or_404(project_id: uuid.UUID, session: AsyncSession):
    project = await ProjectRepository(session).get(project_id)
    if project is None:
        raise NotFoundError("Project not found.")
    return project


async def _get_website_or_404(project_id: uuid.UUID, website_id: uuid.UUID, session: AsyncSession):
    site = await WebsiteRepository(session).get_for_project(project_id, website_id)
    if site is None:
        raise NotFoundError("Website not found.")
    return site


@router.get("", response_model=list[WebsiteOut])
async def list_websites(
    project_id: uuid.UUID, session: AsyncSession = Depends(get_session), workspaces: WorkspaceManager = Depends(get_workspace_manager)
):
    await _get_project_or_404(project_id, session)
    sites = await WebsiteRepository(session).list_for_project(project_id)
    return [WebsiteOut.from_model(s, workspaces.open(project_id, s.workspace_id).list_files()) for s in sites]


@router.get("/{website_id}", response_model=WebsiteOut)
async def get_website(
    project_id: uuid.UUID, website_id: uuid.UUID,
    session: AsyncSession = Depends(get_session), workspaces: WorkspaceManager = Depends(get_workspace_manager),
):
    await _get_project_or_404(project_id, session)
    site = await _get_website_or_404(project_id, website_id, session)
    return WebsiteOut.from_model(site, workspaces.open(project_id, site.workspace_id).list_files())


@router.post("/{website_id}/validate")
async def validate_website(
    project_id: uuid.UUID, website_id: uuid.UUID,
    session: AsyncSession = Depends(get_session), workspaces: WorkspaceManager = Depends(get_workspace_manager),
):
    """Re-run validation against the website's current files without regenerating anything."""
    await _get_project_or_404(project_id, session)
    site = await _get_website_or_404(project_id, website_id, session)
    ws = workspaces.open(project_id, site.workspace_id)
    return validate(site.project_type, ws)


@router.post("/{website_id}/edit", response_model=WebsiteOut)
async def edit_website(
    project_id: uuid.UUID, website_id: uuid.UUID, body: WebsiteEditRequest,
    session: AsyncSession = Depends(get_session), workspaces: WorkspaceManager = Depends(get_workspace_manager),
    provider: LLMProvider = Depends(get_provider),
):
    """Direct edit endpoint (outside chat). Chat-driven edits go through the orchestrator's website tool instead."""
    from app.agents.website_agent import WebsiteAgent, WebsiteAgentError

    await _get_project_or_404(project_id, session)
    site = await _get_website_or_404(project_id, website_id, session)
    ws = workspaces.open(project_id, site.workspace_id)
    agent = WebsiteAgent(provider)
    try:
        await agent.edit(body.instruction, ws, site.project_type)
    except WebsiteAgentError as exc:
        raise UltronError(exc.message) from exc
    v = validate(site.project_type, ws)
    repo = WebsiteRepository(session)
    site = await repo.update_status(site, "ready" if v.valid else "failed", v.model_dump())
    return WebsiteOut.from_model(site, ws.list_files())


@router.get("/{website_id}/export", response_model=ExportResult)
async def export_website(
    project_id: uuid.UUID, website_id: uuid.UUID,
    session: AsyncSession = Depends(get_session), workspaces: WorkspaceManager = Depends(get_workspace_manager),
):
    from app.services.zip_export import export_zip

    await _get_project_or_404(project_id, session)
    site = await _get_website_or_404(project_id, website_id, session)
    ws = workspaces.open(project_id, site.workspace_id)
    return export_zip(ws, workspaces.root / str(project_id) / "exports")


@router.get("/{website_id}/preview")
async def preview_website(
    project_id: uuid.UUID, website_id: uuid.UUID,
    session: AsyncSession = Depends(get_session), workspaces: WorkspaceManager = Depends(get_workspace_manager),
    settings=Depends(get_settings_dep),
):
    await _get_project_or_404(project_id, session)
    site = await _get_website_or_404(project_id, website_id, session)
    result = PreviewService(settings.website_preview_enabled).preview_for(
        project_id=str(project_id), website_id=str(website_id), project_type=site.project_type, status=site.status
    )
    return result


@router.get("/{website_id}/preview/{path:path}")
async def preview_file(
    project_id: uuid.UUID, website_id: uuid.UUID, path: str,
    session: AsyncSession = Depends(get_session), workspaces: WorkspaceManager = Depends(get_workspace_manager),
    settings=Depends(get_settings_dep),
):
    """Serves one file from a static website's workspace, read-only. Every path is re-validated against traversal."""
    await _get_project_or_404(project_id, session)
    site = await _get_website_or_404(project_id, website_id, session)
    if not settings.website_preview_enabled or site.project_type != "static" or site.status != "ready":
        raise NotFoundError("Preview is not available for this website.")
    ws = workspaces.open(project_id, site.workspace_id)
    try:
        target = ws.resolve(path)
    except WorkspaceSecurityError as exc:
        raise _BadPath(str(exc)) from exc
    if not target.is_file():
        raise NotFoundError("File not found in this website.")
    return FileResponse(target)
