import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.json_safety import validate_json_object
from app.models import Project

PROJECT_STATE_MAX_BYTES = 65_536


class ProjectRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, name: str, project_type: str, access_key_hash: str | None = None) -> Project:
        project = Project(
            name=name.strip(),
            project_type=project_type,
            state={},
            access_key_hash=access_key_hash,
        )
        self.session.add(project)
        await self.session.commit()
        await self.session.refresh(project)
        return project

    async def list(self) -> list[Project]:
        result = await self.session.execute(select(Project).order_by(Project.created_at.desc()))
        return list(result.scalars())

    async def get(self, project_id: uuid.UUID) -> Project | None:
        return await self.session.get(Project, project_id)

    async def delete(self, project: Project) -> None:
        await self.session.delete(project)
        await self.session.commit()

    async def update_state(self, project: Project, patch: dict) -> Project:
        """Shallow-merge a JSON-safe patch into project state and enforce its storage limit."""
        project.state = validate_json_object(
            {**(project.state or {}), **patch},
            max_bytes=PROJECT_STATE_MAX_BYTES,
            label="project state",
        )
        await self.session.commit()
        await self.session.refresh(project)
        return project
