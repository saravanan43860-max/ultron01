import uuid
from datetime import datetime, timezone

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import ProjectSession


class ProjectSessionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(
        self,
        session_hash: str,
        project_id: uuid.UUID,
        project_access_key_hash: str,
        expires_at: datetime,
    ) -> ProjectSession:
        await self.session.execute(
            delete(ProjectSession).where(ProjectSession.expires_at <= datetime.now(timezone.utc))
        )
        project_session = ProjectSession(
            session_hash=session_hash,
            project_id=project_id,
            project_access_key_hash=project_access_key_hash,
            expires_at=expires_at,
        )
        self.session.add(project_session)
        await self.session.commit()
        await self.session.refresh(project_session)
        return project_session

    async def get_active(self, session_hash: str, now: datetime) -> ProjectSession | None:
        result = await self.session.execute(
            select(ProjectSession).where(
                ProjectSession.session_hash == session_hash,
                ProjectSession.expires_at > now,
            )
        )
        return result.scalar_one_or_none()

    async def delete(self, project_session: ProjectSession) -> None:
        await self.session.delete(project_session)
        await self.session.commit()
