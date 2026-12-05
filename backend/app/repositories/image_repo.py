import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import ImageAsset


class ImageRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, project_id: uuid.UUID, operation: str, prompt: str, workspace_id: str, spec: dict) -> ImageAsset:
        a = ImageAsset(project_id=project_id, operation=operation, prompt=prompt[:4000], status="draft",
                        workspace_id=workspace_id, spec=spec, last_result={})
        self.session.add(a)
        await self.session.commit()
        await self.session.refresh(a)
        return a

    async def get(self, image_id: uuid.UUID) -> ImageAsset | None:
        return await self.session.get(ImageAsset, image_id)

    async def get_for_project(self, project_id: uuid.UUID, image_id: uuid.UUID) -> ImageAsset | None:
        a = await self.get(image_id)
        return a if a and a.project_id == project_id else None

    async def list_for_project(self, project_id: uuid.UUID) -> list[ImageAsset]:
        rows = await self.session.execute(
            select(ImageAsset).where(ImageAsset.project_id == project_id).order_by(ImageAsset.created_at.desc())
        )
        return list(rows.scalars())

    async def update_status(self, a: ImageAsset, status: str, last_result: dict[str, Any] | None = None) -> ImageAsset:
        a.status = status
        if last_result is not None:
            a.last_result = last_result
        await self.session.commit()
        await self.session.refresh(a)
        return a

    async def update_content(self, a: ImageAsset, *, operation: str, prompt: str, width: int, height: int, format: str,
                              spec: dict, status: str, last_result: dict[str, Any], bump_version: bool = False) -> ImageAsset:
        a.operation = operation
        a.prompt = prompt[:4000]
        a.width = width
        a.height = height
        a.format = format
        a.spec = spec
        a.status = status
        a.last_result = last_result
        if bump_version:
            a.version += 1
        await self.session.commit()
        await self.session.refresh(a)
        return a
