import uuid

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_provider, get_workspace_manager
from app.core.config import get_settings
from app.core.errors import NotFoundError, UltronError
from app.db.session import get_session
from app.providers import LLMProvider
from app.repositories.document_repo import DocumentRepository
from app.repositories.project_repo import ProjectRepository
from app.schemas.document import DocumentEditRequest, DocumentExportResult, DocumentFormat, DocumentOut, DocumentSpecification
from app.services.document_validator import validate
from app.services.workspace import WorkspaceManager

router = APIRouter(prefix="/projects/{project_id}/documents", tags=["documents"])
_CATEGORY = "documents"


class _UnsupportedFormat(UltronError):
    error_code = "UNSUPPORTED_FORMAT"


async def _get_project_or_404(project_id: uuid.UUID, session: AsyncSession):
    project = await ProjectRepository(session).get(project_id)
    if project is None:
        raise NotFoundError("Project not found.")
    return project


async def _get_document_or_404(project_id: uuid.UUID, document_id: uuid.UUID, session: AsyncSession):
    doc = await DocumentRepository(session).get_for_project(project_id, document_id)
    if doc is None:
        raise NotFoundError("Document not found.")
    return doc


def _ws(workspaces: WorkspaceManager, project_id: uuid.UUID, workspace_id: str):
    settings = get_settings()
    return workspaces.open(project_id, workspace_id, category=_CATEGORY, max_file_size=settings.document_max_file_size)


@router.get("", response_model=list[DocumentOut])
async def list_documents(
    project_id: uuid.UUID, session: AsyncSession = Depends(get_session), workspaces: WorkspaceManager = Depends(get_workspace_manager)
):
    await _get_project_or_404(project_id, session)
    docs = await DocumentRepository(session).list_for_project(project_id)
    return [DocumentOut.from_model(d, _ws(workspaces, project_id, d.workspace_id).list_files()) for d in docs]


@router.get("/{document_id}", response_model=DocumentOut)
async def get_document(
    project_id: uuid.UUID, document_id: uuid.UUID,
    session: AsyncSession = Depends(get_session), workspaces: WorkspaceManager = Depends(get_workspace_manager),
):
    await _get_project_or_404(project_id, session)
    doc = await _get_document_or_404(project_id, document_id, session)
    return DocumentOut.from_model(doc, _ws(workspaces, project_id, doc.workspace_id).list_files())


@router.post("/{document_id}/validate")
async def validate_document(
    project_id: uuid.UUID, document_id: uuid.UUID,
    session: AsyncSession = Depends(get_session), workspaces: WorkspaceManager = Depends(get_workspace_manager),
) -> dict[str, dict]:
    """Re-validates every format currently generated for this document, without regenerating anything."""
    await _get_project_or_404(project_id, session)
    doc = await _get_document_or_404(project_id, document_id, session)
    ws = _ws(workspaces, project_id, doc.workspace_id)
    files = ws.list_files()
    results: dict[str, dict] = {}
    for fmt in doc.formats_generated:
        filename = next((f for f in files if f.endswith(f".{fmt}")), "")
        results[fmt] = validate(fmt, filename, ws).model_dump()
    return results


@router.post("/{document_id}/edit", response_model=DocumentOut)
async def edit_document(
    project_id: uuid.UUID, document_id: uuid.UUID, body: DocumentEditRequest,
    session: AsyncSession = Depends(get_session), workspaces: WorkspaceManager = Depends(get_workspace_manager),
    provider: LLMProvider = Depends(get_provider),
):
    """Direct edit endpoint (outside chat). Chat-driven edits go through the orchestrator's document tool instead."""
    from app.agents.document_agent import DocumentAgent, DocumentAgentError

    await _get_project_or_404(project_id, session)
    doc = await _get_document_or_404(project_id, document_id, session)
    ws = _ws(workspaces, project_id, doc.workspace_id)
    settings = get_settings()
    agent = DocumentAgent(provider, max_sections=settings.document_max_sections, max_table_rows=settings.document_max_table_rows,
                           max_table_cols=settings.document_max_table_cols)
    current_spec = DocumentSpecification.model_validate(doc.spec)
    try:
        new_spec = await agent.edit(body.instruction, current_spec)
    except DocumentAgentError as exc:
        raise UltronError(exc.message) from exc

    filenames = {}
    for fmt in doc.formats_generated or ["pdf"]:
        try:
            filename, v = agent.generate_and_validate(new_spec, fmt, ws)
        except DocumentAgentError as exc:
            raise UltronError(exc.message) from exc
        if not v.valid:
            raise UltronError(f"The edited {fmt.upper()} failed validation: " + "; ".join(i.problem for i in v.issues))
        filenames[fmt] = filename

    repo = DocumentRepository(session)
    doc = await repo.update_content(
        doc, spec=new_spec.model_dump(), formats_generated=list(filenames), status="ready",
        last_result={"filenames": filenames}, bump_version=True,
        title=new_spec.title, document_type=new_spec.document_type,
    )
    return DocumentOut.from_model(doc, ws.list_files())


@router.get("/{document_id}/export/{format}")
async def export_document(
    project_id: uuid.UUID, document_id: uuid.UUID, format: DocumentFormat,
    session: AsyncSession = Depends(get_session), workspaces: WorkspaceManager = Depends(get_workspace_manager),
):
    """Downloads the requested format directly, if it has actually been generated for this document."""
    await _get_project_or_404(project_id, session)
    doc = await _get_document_or_404(project_id, document_id, session)
    if format not in (doc.formats_generated or []):
        raise _UnsupportedFormat(f"This document has not been generated as {format.upper()}. Ask to export it in that format first.")
    ws = _ws(workspaces, project_id, doc.workspace_id)
    filename = next((f for f in ws.list_files() if f.endswith(f".{format}")), None)
    if not filename:
        return DocumentExportResult(success=False, format=format, message=f"No {format} file was found in the workspace.")
    path = ws.resolve(filename)
    return FileResponse(path, filename=filename, media_type="application/pdf" if format == "pdf" else
                         "application/vnd.openxmlformats-officedocument.wordprocessingml.document")
