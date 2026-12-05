import uuid

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_provider, get_workspace_manager
from app.core.config import get_settings
from app.core.errors import NotFoundError, UltronError
from app.db.session import get_session
from app.providers import LLMProvider
from app.repositories.excel_repo import ExcelRepository
from app.repositories.project_repo import ProjectRepository
from app.schemas.excel import ExcelEditRequest, ExcelOut, ExcelSpecification
from app.services.excel_generator import pin_filename
from app.services.excel_validator import validate
from app.services.workspace import WorkspaceManager

router = APIRouter(prefix="/projects/{project_id}/excels", tags=["excels"])
_CATEGORY = "excel"


async def _get_project_or_404(project_id: uuid.UUID, session: AsyncSession):
    project = await ProjectRepository(session).get(project_id)
    if project is None:
        raise NotFoundError("Project not found.")
    return project


async def _get_workbook_or_404(project_id: uuid.UUID, workbook_id: uuid.UUID, session: AsyncSession):
    wb = await ExcelRepository(session).get_for_project(project_id, workbook_id)
    if wb is None:
        raise NotFoundError("Excel workbook not found.")
    return wb


def _ws(workspaces: WorkspaceManager, project_id: uuid.UUID, workspace_id: str):
    settings = get_settings()
    return workspaces.open(project_id, workspace_id, category=_CATEGORY, max_file_size=settings.excel_max_file_size)


@router.get("", response_model=list[ExcelOut])
async def list_excels(
    project_id: uuid.UUID, session: AsyncSession = Depends(get_session), workspaces: WorkspaceManager = Depends(get_workspace_manager)
):
    await _get_project_or_404(project_id, session)
    workbooks = await ExcelRepository(session).list_for_project(project_id)
    return [ExcelOut.from_model(w, _ws(workspaces, project_id, w.workspace_id).list_files()) for w in workbooks]


@router.get("/{excel_id}", response_model=ExcelOut)
async def get_excel(
    project_id: uuid.UUID, excel_id: uuid.UUID,
    session: AsyncSession = Depends(get_session), workspaces: WorkspaceManager = Depends(get_workspace_manager),
):
    await _get_project_or_404(project_id, session)
    wb = await _get_workbook_or_404(project_id, excel_id, session)
    return ExcelOut.from_model(wb, _ws(workspaces, project_id, wb.workspace_id).list_files())


@router.post("/{excel_id}/validate")
async def validate_excel(
    project_id: uuid.UUID, excel_id: uuid.UUID,
    session: AsyncSession = Depends(get_session), workspaces: WorkspaceManager = Depends(get_workspace_manager),
) -> dict:
    """Re-validates the workbook against its stored specification, without regenerating anything."""
    await _get_project_or_404(project_id, session)
    wb = await _get_workbook_or_404(project_id, excel_id, session)
    ws = _ws(workspaces, project_id, wb.workspace_id)
    filename = next((f for f in ws.list_files() if f.endswith(".xlsx")), "")
    spec = ExcelSpecification.model_validate(wb.spec)
    return validate(filename, ws, spec).model_dump()


@router.post("/{excel_id}/edit", response_model=ExcelOut)
async def edit_excel(
    project_id: uuid.UUID, excel_id: uuid.UUID, body: ExcelEditRequest,
    session: AsyncSession = Depends(get_session), workspaces: WorkspaceManager = Depends(get_workspace_manager),
    provider: LLMProvider = Depends(get_provider),
):
    """Direct edit endpoint (outside chat). Chat-driven edits go through the orchestrator's Excel tool instead."""
    from app.agents.excel_agent import ExcelAgent, ExcelAgentError

    await _get_project_or_404(project_id, session)
    wb = await _get_workbook_or_404(project_id, excel_id, session)
    ws = _ws(workspaces, project_id, wb.workspace_id)
    settings = get_settings()
    agent = ExcelAgent(provider, max_sheets=settings.excel_max_sheets, max_rows=settings.excel_max_rows,
                        max_columns=settings.excel_max_columns, max_cells=settings.excel_max_cells)
    current_spec = ExcelSpecification.model_validate(wb.spec)
    try:
        new_spec = await agent.edit(body.instruction, current_spec)
    except ExcelAgentError as exc:
        raise UltronError(exc.message) from exc
    if (wb.last_result or {}).get("filename"):
        new_spec = pin_filename(new_spec, wb.last_result["filename"])

    try:
        filename, v = agent.generate_and_validate(new_spec, ws)
    except ExcelAgentError as exc:
        raise UltronError(exc.message) from exc
    if not v.valid:
        raise UltronError("The edited workbook failed validation: " + "; ".join(i.problem for i in v.issues))

    repo = ExcelRepository(session)
    sheet_names = [s.name[:31] for s in new_spec.sheets]
    wb = await repo.update_content(
        wb, spec=new_spec.model_dump(), sheet_names=sheet_names, status="ready",
        last_result={"filename": filename}, bump_version=True, title=new_spec.title,
    )
    return ExcelOut.from_model(wb, ws.list_files())


@router.get("/{excel_id}/export")
async def export_excel(
    project_id: uuid.UUID, excel_id: uuid.UUID,
    session: AsyncSession = Depends(get_session), workspaces: WorkspaceManager = Depends(get_workspace_manager),
):
    """Downloads the real .xlsx bytes for this workbook."""
    await _get_project_or_404(project_id, session)
    wb = await _get_workbook_or_404(project_id, excel_id, session)
    ws = _ws(workspaces, project_id, wb.workspace_id)
    filename = next((f for f in ws.list_files() if f.endswith(".xlsx")), None)
    if not filename:
        raise NotFoundError("No .xlsx file was found in this workbook's workspace.")
    path = ws.resolve(filename)
    return FileResponse(path, filename=filename, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
