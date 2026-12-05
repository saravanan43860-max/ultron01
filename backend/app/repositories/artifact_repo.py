from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.artifact_types import ArtifactType
from app.models import Artifact, ArtifactVersion


class ArtifactRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(
        self,
        *,
        project_id: uuid.UUID,
        name: str,
        artifact_type: ArtifactType,
        workspace_id: str,
        location: str,
        metadata: dict[str, Any],
    ) -> tuple[Artifact, ArtifactVersion]:
        artifact = Artifact(
            project_id=project_id,
            name=name,
            artifact_type=artifact_type.value,
            workspace_id=workspace_id,
            location=location,
            metadata_json=metadata,
        )
        self.session.add(artifact)
        await self.session.flush()
        version = ArtifactVersion(
            artifact_id=artifact.id,
            version_number=1,
            location=location,
            metadata_json=metadata,
        )
        self.session.add(version)
        await self.session.commit()
        await self.session.refresh(artifact)
        await self.session.refresh(version)
        return artifact, version

    async def get_for_project(self, project_id: uuid.UUID, artifact_id: uuid.UUID) -> Artifact | None:
        return await self.session.scalar(
            select(Artifact).where(Artifact.project_id == project_id, Artifact.id == artifact_id)
        )

    async def list_for_project(self, project_id: uuid.UUID, limit: int | None = None) -> list[Artifact]:
        statement = select(Artifact).where(Artifact.project_id == project_id).order_by(
            Artifact.created_at.desc(), Artifact.id
        )
        if limit is not None:
            statement = statement.limit(limit)
        rows = await self.session.scalars(
            statement
        )
        return list(rows)

    async def next_version_number(self, artifact_id: uuid.UUID) -> int:
        latest = await self.session.scalar(
            select(func.max(ArtifactVersion.version_number)).where(ArtifactVersion.artifact_id == artifact_id)
        )
        return (latest or 0) + 1

    async def create_version(
        self,
        artifact: Artifact,
        *,
        version_number: int,
        location: str,
        metadata: dict[str, Any],
    ) -> ArtifactVersion:
        version = ArtifactVersion(
            artifact_id=artifact.id,
            version_number=version_number,
            location=location,
            metadata_json=metadata,
        )
        artifact.location = location
        artifact.updated_at = datetime.now(timezone.utc)
        self.session.add(version)
        await self.session.commit()
        await self.session.refresh(artifact)
        await self.session.refresh(version)
        return version

    async def list_versions(self, artifact_id: uuid.UUID) -> list[ArtifactVersion]:
        rows = await self.session.scalars(
            select(ArtifactVersion)
            .where(ArtifactVersion.artifact_id == artifact_id)
            .order_by(ArtifactVersion.version_number)
        )
        return list(rows)

    async def latest_version(self, artifact_id: uuid.UUID) -> ArtifactVersion | None:
        return await self.session.scalar(
            select(ArtifactVersion)
            .where(ArtifactVersion.artifact_id == artifact_id)
            .order_by(ArtifactVersion.version_number.desc())
            .limit(1)
        )

    async def get_version(self, artifact_id: uuid.UUID, version_id: uuid.UUID) -> ArtifactVersion | None:
        return await self.session.scalar(
            select(ArtifactVersion).where(
                ArtifactVersion.artifact_id == artifact_id, ArtifactVersion.id == version_id
            )
        )
