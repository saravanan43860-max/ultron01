import uuid

from fastapi import APIRouter, Depends, Header, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import NotFoundError
from app.api.security import (
    AuthenticationRequiredError,
    generate_project_access_key,
    hash_access_key,
    require_admin_access,
)
from app.db.session import get_session
from app.repositories.project_repo import ProjectRepository
from app.schemas.memory import ProjectContextOut, ProjectContextUpdate
from app.schemas.project import ProjectCreate, ProjectCreated, ProjectOut
from app.services.memory_service import ProjectContextService

router = APIRouter(prefix="/projects", tags=["projects"])


def _repo(session: AsyncSession = Depends(get_session)) -> ProjectRepository:
    return ProjectRepository(session)


@router.post(
    "",
    response_model=ProjectCreated,
    status_code=201,
    dependencies=[Depends(require_admin_access)],
)
async def create_project(body: ProjectCreate, repo: ProjectRepository = Depends(_repo)):
    access_token = generate_project_access_key()
    project = await repo.create(body.name, body.project_type, hash_access_key(access_token))
    return ProjectCreated(
        **ProjectOut.model_validate(project).model_dump(),
        access_token=access_token,
    )


@router.get("", response_model=list[ProjectOut], dependencies=[Depends(require_admin_access)])
async def list_projects(repo: ProjectRepository = Depends(_repo)):
    return await repo.list()


@router.get("/{project_id}", response_model=ProjectOut)
async def get_project(project_id: uuid.UUID, repo: ProjectRepository = Depends(_repo)):
    project = await repo.get(project_id)
    if project is None:
        raise NotFoundError("Project not found.")
    return project


@router.post("/{project_id}/access-token", response_model=ProjectCreated)
async def rotate_project_access_token(
    project_id: uuid.UUID,
    repo: ProjectRepository = Depends(_repo),
    authorization: str | None = Header(default=None),
):
    from app.api.security import _bearer_token, _is_admin, _require_auth_configuration
    from app.core.config import get_settings

    if get_settings().production_auth_enabled:
        _require_auth_configuration()
        if not _is_admin(_bearer_token(authorization)):
            raise AuthenticationRequiredError("A valid administrator bearer token is required.")
    project = await repo.get(project_id)
    if project is None:
        raise NotFoundError("Project not found.")
    access_token = generate_project_access_key()
    project.access_key_hash = hash_access_key(access_token)
    await repo.session.commit()
    await repo.session.refresh(project)
    return ProjectCreated(
        **ProjectOut.model_validate(project).model_dump(),
        access_token=access_token,
    )


@router.get("/{project_id}/context", response_model=ProjectContextOut)
async def get_project_context(project_id: uuid.UUID, session: AsyncSession = Depends(get_session)):
    context = await ProjectContextService(session).get(project_id)
    return ProjectContextOut(project_id=project_id, context=context)


@router.put("/{project_id}/context", response_model=ProjectContextOut)
async def update_project_context(
    project_id: uuid.UUID, body: ProjectContextUpdate, session: AsyncSession = Depends(get_session)
):
    context = await ProjectContextService(session).update(project_id, body.context)
    return ProjectContextOut(project_id=project_id, context=context)


@router.delete("/{project_id}", status_code=204)
async def delete_project(project_id: uuid.UUID, repo: ProjectRepository = Depends(_repo)):
    project = await repo.get(project_id)
    if project is None:
        raise NotFoundError("Project not found.")
    await repo.delete(project)
    return Response(status_code=204)
