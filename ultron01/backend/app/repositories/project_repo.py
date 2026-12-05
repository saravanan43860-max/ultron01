import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Project


class ProjectRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, name: str, project_type: str) -> Project:
        project = Project(name=name.strip(), project_type=project_type, state={})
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
        """Shallow-merge `patch` into the project's structured state (project memory) and persist it."""
        project.state = {**(project.state or {}), **patch}
        await self.session.commit()
        await self.session.refresh(project)
        return project
