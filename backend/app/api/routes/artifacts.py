from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_workspace_manager
from app.db.session import get_session
from app.schemas.artifact import ArtifactCreate, ArtifactOut, ArtifactVersionCreate, ArtifactVersionOut
from app.services.artifact_service import ArtifactService
from app.services.workspace import WorkspaceManager

router = APIRouter(prefix="/projects/{project_id}/artifacts", tags=["artifacts"])


@router.post("", response_model=ArtifactOut, status_code=201)
async def create_artifact(
    project_id: uuid.UUID,
    body: ArtifactCreate,
    session: AsyncSession = Depends(get_session),
    workspaces: WorkspaceManager = Depends(get_workspace_manager),
):
    return await ArtifactService(session, workspaces).create(project_id, body)


@router.get("", response_model=list[ArtifactOut])
async def list_artifacts(
    project_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
    workspaces: WorkspaceManager = Depends(get_workspace_manager),
):
    return await ArtifactService(session, workspaces).list_for_project(project_id)


@router.get("/{artifact_id}", response_model=ArtifactOut)
async def get_artifact(
    project_id: uuid.UUID,
    artifact_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
    workspaces: WorkspaceManager = Depends(get_workspace_manager),
):
    return await ArtifactService(session, workspaces).get(project_id, artifact_id)


@router.post("/{artifact_id}/versions", response_model=ArtifactVersionOut, status_code=201)
async def create_artifact_version(
    project_id: uuid.UUID,
    artifact_id: uuid.UUID,
    body: ArtifactVersionCreate,
    session: AsyncSession = Depends(get_session),
    workspaces: WorkspaceManager = Depends(get_workspace_manager),
):
    return await ArtifactService(session, workspaces).create_version(project_id, artifact_id, body)


@router.get("/{artifact_id}/versions", response_model=list[ArtifactVersionOut])
async def list_artifact_versions(
    project_id: uuid.UUID,
    artifact_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
    workspaces: WorkspaceManager = Depends(get_workspace_manager),
):
    return await ArtifactService(session, workspaces).list_versions(project_id, artifact_id)


@router.get("/{artifact_id}/versions/latest", response_model=ArtifactVersionOut)
async def get_latest_artifact_version(
    project_id: uuid.UUID,
    artifact_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
    workspaces: WorkspaceManager = Depends(get_workspace_manager),
):
    return await ArtifactService(session, workspaces).latest_version(project_id, artifact_id)


@router.get("/{artifact_id}/versions/{version_id}", response_model=ArtifactVersionOut)
async def get_artifact_version(
    project_id: uuid.UUID,
    artifact_id: uuid.UUID,
    version_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
    workspaces: WorkspaceManager = Depends(get_workspace_manager),
):
    return await ArtifactService(session, workspaces).get_version(project_id, artifact_id, version_id)
