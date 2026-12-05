from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import InvalidRequestError, NotFoundError
from app.core.json_safety import JsonDataError, validate_json_object
from app.repositories.artifact_repo import ArtifactRepository
from app.repositories.project_repo import ProjectRepository
from app.schemas.artifact import (
    ARTIFACT_LOCATION_MAX_CHARS,
    ARTIFACT_METADATA_MAX_BYTES,
    ArtifactCreate,
    ArtifactVersionCreate,
)
from app.services.workspace import WorkspaceManager, WorkspaceSecurityError, validate_relative_path


class ArtifactService:
    """Project-scoped artifact registry with paths confined to per-artifact workspaces."""

    def __init__(self, session: AsyncSession, workspaces: WorkspaceManager) -> None:
        self.artifacts = ArtifactRepository(session)
        self.projects = ProjectRepository(session)
        self.workspaces = workspaces

    async def create(self, project_id: uuid.UUID, body: ArtifactCreate):
        await self._require_project(project_id)
        location = self._safe_relative_location(body.location)
        metadata = self._safe_metadata(body.metadata)
        workspace_id = uuid.uuid4().hex
        workspace = self.workspaces.open(project_id, workspace_id, category="artifacts")
        self._resolve_location(workspace, self._version_location(1, location))
        workspace.ensure()
        artifact, _ = await self.artifacts.create(
            project_id=project_id,
            name=body.name,
            artifact_type=body.artifact_type,
            workspace_id=workspace_id,
            location=self._version_location(1, location),
            metadata=metadata,
        )
        return artifact

    async def list_for_project(self, project_id: uuid.UUID):
        await self._require_project(project_id)
        return await self.artifacts.list_for_project(project_id)

    async def get(self, project_id: uuid.UUID, artifact_id: uuid.UUID):
        await self._require_project(project_id)
        artifact = await self.artifacts.get_for_project(project_id, artifact_id)
        if artifact is None:
            raise NotFoundError("Artifact not found.")
        return artifact

    async def create_version(
        self, project_id: uuid.UUID, artifact_id: uuid.UUID, body: ArtifactVersionCreate
    ):
        artifact = await self.get(project_id, artifact_id)
        latest = await self.artifacts.latest_version(artifact.id)
        if latest is None:
            raise NotFoundError("Artifact version not found.")
        relative_location = (
            self._safe_relative_location(body.location)
            if body.location is not None
            else self._relative_from_version(latest.location)
        )
        version_number = await self.artifacts.next_version_number(artifact.id)
        location = self._version_location(version_number, relative_location)
        workspace = self.workspaces.open(project_id, artifact.workspace_id, category="artifacts")
        self._resolve_location(workspace, location)
        metadata = self._safe_metadata(body.metadata)
        return await self.artifacts.create_version(
            artifact,
            version_number=version_number,
            location=location,
            metadata=metadata,
        )

    async def list_versions(self, project_id: uuid.UUID, artifact_id: uuid.UUID):
        artifact = await self.get(project_id, artifact_id)
        return await self.artifacts.list_versions(artifact.id)

    async def latest_version(self, project_id: uuid.UUID, artifact_id: uuid.UUID):
        artifact = await self.get(project_id, artifact_id)
        version = await self.artifacts.latest_version(artifact.id)
        if version is None:
            raise NotFoundError("Artifact version not found.")
        return version

    async def get_version(self, project_id: uuid.UUID, artifact_id: uuid.UUID, version_id: uuid.UUID):
        artifact = await self.get(project_id, artifact_id)
        version = await self.artifacts.get_version(artifact.id, version_id)
        if version is None:
            raise NotFoundError("Artifact version not found.")
        return version

    async def _require_project(self, project_id: uuid.UUID) -> None:
        if await self.projects.get(project_id) is None:
            raise NotFoundError("Project not found.")

    @staticmethod
    def _safe_metadata(value: dict[str, Any]) -> dict[str, Any]:
        try:
            return validate_json_object(value, max_bytes=ARTIFACT_METADATA_MAX_BYTES, label="metadata")
        except JsonDataError as exc:
            raise InvalidRequestError(str(exc)) from exc

    @staticmethod
    def _safe_relative_location(location: str) -> str:
        if len(location) > ARTIFACT_LOCATION_MAX_CHARS:
            raise InvalidRequestError("location exceeds the configured size limit.")
        try:
            normalized = str(validate_relative_path(location))
        except WorkspaceSecurityError as exc:
            raise InvalidRequestError("location must be a safe workspace-relative path.") from exc
        if len(normalized) > ARTIFACT_LOCATION_MAX_CHARS:
            raise InvalidRequestError("location exceeds the configured size limit.")
        return normalized

    @staticmethod
    def _version_location(version_number: int, relative_location: str) -> str:
        return f"versions/{version_number}/{relative_location}"

    @staticmethod
    def _relative_from_version(location: str) -> str:
        parts = location.split("/", 2)
        if len(parts) != 3 or parts[0] != "versions" or not parts[1].isdigit():
            raise InvalidRequestError("Stored artifact version location is invalid.")
        return ArtifactService._safe_relative_location(parts[2])

    @staticmethod
    def _resolve_location(workspace, location: str):
        try:
            workspace.resolve(location)
        except WorkspaceSecurityError as exc:
            raise InvalidRequestError("location escapes the artifact workspace.") from exc
