import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Website


class WebsiteRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, project_id: uuid.UUID, name: str, project_type: str, workspace_id: str, spec: dict) -> Website:
        site = Website(project_id=project_id, name=name[:120], project_type=project_type, status="draft",
                        workspace_id=workspace_id, spec=spec, last_result={})
        self.session.add(site)
        await self.session.commit()
        await self.session.refresh(site)
        return site

    async def get(self, website_id: uuid.UUID) -> Website | None:
        return await self.session.get(Website, website_id)

    async def get_for_project(self, project_id: uuid.UUID, website_id: uuid.UUID) -> Website | None:
        site = await self.get(website_id)
        return site if site and site.project_id == project_id else None

    async def list_for_project(self, project_id: uuid.UUID) -> list[Website]:
        rows = await self.session.execute(
            select(Website).where(Website.project_id == project_id).order_by(Website.created_at.desc())
        )
        return list(rows.scalars())

    async def latest_for_project(self, project_id: uuid.UUID) -> Website | None:
        sites = await self.list_for_project(project_id)
        return sites[0] if sites else None

    async def update_status(self, site: Website, status: str, last_result: dict[str, Any] | None = None) -> Website:
        site.status = status
        if last_result is not None:
            site.last_result = last_result
        await self.session.commit()
        await self.session.refresh(site)
        return site
