import uuid

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_provider, get_workspace_manager
from app.core.config import get_settings
from app.core.errors import NotFoundError, UltronError
from app.db.session import get_session
from app.providers import LLMProvider
from app.repositories.pptx_repo import PptxRepository
from app.repositories.project_repo import ProjectRepository
from app.schemas.pptx import PptxEditRequest, PptxOut, PresentationSpecification
from app.services.pptx_generator import pin_filename
from app.services.pptx_validator import validate
from app.services.workspace import WorkspaceManager

router = APIRouter(prefix="/projects/{project_id}/ppts", tags=["presentations"])
_CATEGORY = "presentations"


async def _get_project_or_404(project_id: uuid.UUID, session: AsyncSession):
    project = await ProjectRepository(session).get(project_id)
    if project is None:
        raise NotFoundError("Project not found.")
    return project


async def _get_presentation_or_404(project_id: uuid.UUID, ppt_id: uuid.UUID, session: AsyncSession):
    p = await PptxRepository(session).get_for_project(project_id, ppt_id)
    if p is None:
        raise NotFoundError("Presentation not found.")
    return p


def _ws(workspaces: WorkspaceManager, project_id: uuid.UUID, workspace_id: str):
    settings = get_settings()
    return workspaces.open(project_id, workspace_id, category=_CATEGORY, max_file_size=settings.pptx_max_file_size)


@router.get("", response_model=list[PptxOut])
async def list_ppts(
    project_id: uuid.UUID, session: AsyncSession = Depends(get_session), workspaces: WorkspaceManager = Depends(get_workspace_manager)
):
    await _get_project_or_404(project_id, session)
    presentations = await PptxRepository(session).list_for_project(project_id)
    return [PptxOut.from_model(p, _ws(workspaces, project_id, p.workspace_id).list_files()) for p in presentations]


@router.get("/{ppt_id}", response_model=PptxOut)
async def get_ppt(
    project_id: uuid.UUID, ppt_id: uuid.UUID,
    session: AsyncSession = Depends(get_session), workspaces: WorkspaceManager = Depends(get_workspace_manager),
):
    await _get_project_or_404(project_id, session)
    p = await _get_presentation_or_404(project_id, ppt_id, session)
    return PptxOut.from_model(p, _ws(workspaces, project_id, p.workspace_id).list_files())


@router.post("/{ppt_id}/validate")
async def validate_ppt(
    project_id: uuid.UUID, ppt_id: uuid.UUID,
    session: AsyncSession = Depends(get_session), workspaces: WorkspaceManager = Depends(get_workspace_manager),
) -> dict:
    """Re-validates the presentation against its stored specification, without regenerating anything."""
    await _get_project_or_404(project_id, session)
    p = await _get_presentation_or_404(project_id, ppt_id, session)
    ws = _ws(workspaces, project_id, p.workspace_id)
    filename = next((f for f in ws.list_files() if f.endswith(".pptx")), "")
    spec = PresentationSpecification.model_validate(p.spec)
    return validate(filename, ws, spec).model_dump()


@router.post("/{ppt_id}/edit", response_model=PptxOut)
async def edit_ppt(
    project_id: uuid.UUID, ppt_id: uuid.UUID, body: PptxEditRequest,
    session: AsyncSession = Depends(get_session), workspaces: WorkspaceManager = Depends(get_workspace_manager),
    provider: LLMProvider = Depends(get_provider),
):
    """Direct edit endpoint (outside chat). Chat-driven edits go through the orchestrator's PowerPoint tool instead."""
    from app.agents.pptx_agent import PptxAgent, PptxAgentError

    await _get_project_or_404(project_id, session)
    p = await _get_presentation_or_404(project_id, ppt_id, session)
    ws = _ws(workspaces, project_id, p.workspace_id)
    settings = get_settings()
    agent = PptxAgent(provider, max_slides=settings.pptx_max_slides)
    current_spec = PresentationSpecification.model_validate(p.spec)
    try:
        new_spec = await agent.edit(body.instruction, current_spec)
    except PptxAgentError as exc:
        raise UltronError(exc.message) from exc
    if (p.last_result or {}).get("filename"):
        new_spec = pin_filename(new_spec, p.last_result["filename"])

    try:
        filename, v = agent.generate_and_validate(new_spec, ws)
    except PptxAgentError as exc:
        raise UltronError(exc.message) from exc
    if not v.valid:
        raise UltronError("The edited presentation failed validation: " + "; ".join(i.problem for i in v.issues))

    repo = PptxRepository(session)
    p = await repo.update_content(
        p, spec=new_spec.model_dump(), slide_count=len(new_spec.slides), status="ready",
        last_result={"filename": filename}, bump_version=True, title=new_spec.title,
    )
    return PptxOut.from_model(p, ws.list_files())


@router.get("/{ppt_id}/export")
async def export_ppt(
    project_id: uuid.UUID, ppt_id: uuid.UUID,
    session: AsyncSession = Depends(get_session), workspaces: WorkspaceManager = Depends(get_workspace_manager),
):
    """Downloads the real .pptx bytes for this presentation."""
    await _get_project_or_404(project_id, session)
    p = await _get_presentation_or_404(project_id, ppt_id, session)
    ws = _ws(workspaces, project_id, p.workspace_id)
    filename = next((f for f in ws.list_files() if f.endswith(".pptx")), None)
    if not filename:
        raise NotFoundError("No .pptx file was found in this presentation's workspace.")
    path = ws.resolve(filename)
    return FileResponse(path, filename=filename, media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation")
