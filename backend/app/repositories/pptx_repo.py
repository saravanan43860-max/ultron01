import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Presentation


class PptxRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, project_id: uuid.UUID, title: str, workspace_id: str, spec: dict, slide_count: int) -> Presentation:
        p = Presentation(project_id=project_id, title=title[:200], status="draft", workspace_id=workspace_id,
                          spec=spec, slide_count=slide_count, last_result={})
        self.session.add(p)
        await self.session.commit()
        await self.session.refresh(p)
        return p

    async def get(self, presentation_id: uuid.UUID) -> Presentation | None:
        return await self.session.get(Presentation, presentation_id)

    async def get_for_project(self, project_id: uuid.UUID, presentation_id: uuid.UUID) -> Presentation | None:
        p = await self.get(presentation_id)
        return p if p and p.project_id == project_id else None

    async def list_for_project(self, project_id: uuid.UUID) -> list[Presentation]:
        rows = await self.session.execute(
            select(Presentation).where(Presentation.project_id == project_id).order_by(Presentation.created_at.desc())
        )
        return list(rows.scalars())

    async def update_status(self, p: Presentation, status: str, last_result: dict[str, Any] | None = None) -> Presentation:
        p.status = status
        if last_result is not None:
            p.last_result = last_result
        await self.session.commit()
        await self.session.refresh(p)
        return p

    async def update_content(self, p: Presentation, *, spec: dict, slide_count: int, status: str,
                              last_result: dict[str, Any], bump_version: bool = False, title: str | None = None) -> Presentation:
        p.spec = spec
        p.slide_count = slide_count
        p.status = status
        p.last_result = last_result
        if title is not None:
            p.title = title[:200]
        if bump_version:
            p.version += 1
        await self.session.commit()
        await self.session.refresh(p)
        return p
