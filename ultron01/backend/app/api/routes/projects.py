import uuid

from fastapi import APIRouter, Depends, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import NotFoundError
from app.db.session import get_session
from app.repositories.project_repo import ProjectRepository
from app.schemas.project import ProjectCreate, ProjectOut

router = APIRouter(prefix="/projects", tags=["projects"])


def _repo(session: AsyncSession = Depends(get_session)) -> ProjectRepository:
    return ProjectRepository(session)


@router.post("", response_model=ProjectOut, status_code=201)
async def create_project(body: ProjectCreate, repo: ProjectRepository = Depends(_repo)):
    return await repo.create(body.name, body.project_type)


@router.get("", response_model=list[ProjectOut])
async def list_projects(repo: ProjectRepository = Depends(_repo)):
    return await repo.list()


@router.get("/{project_id}", response_model=ProjectOut)
async def get_project(project_id: uuid.UUID, repo: ProjectRepository = Depends(_repo)):
    project = await repo.get(project_id)
    if project is None:
        raise NotFoundError("Project not found.")
    return project


@router.delete("/{project_id}", status_code=204)
async def delete_project(project_id: uuid.UUID, repo: ProjectRepository = Depends(_repo)):
    project = await repo.get(project_id)
    if project is None:
        raise NotFoundError("Project not found.")
    await repo.delete(project)
    return Response(status_code=204)
