import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import ExcelWorkbook


class ExcelRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, project_id: uuid.UUID, title: str, workspace_id: str, spec: dict, sheet_names: list[str]) -> ExcelWorkbook:
        wb = ExcelWorkbook(project_id=project_id, title=title[:200], status="draft", workspace_id=workspace_id,
                            spec=spec, sheet_names=sheet_names, last_result={})
        self.session.add(wb)
        await self.session.commit()
        await self.session.refresh(wb)
        return wb

    async def get(self, workbook_id: uuid.UUID) -> ExcelWorkbook | None:
        return await self.session.get(ExcelWorkbook, workbook_id)

    async def get_for_project(self, project_id: uuid.UUID, workbook_id: uuid.UUID) -> ExcelWorkbook | None:
        wb = await self.get(workbook_id)
        return wb if wb and wb.project_id == project_id else None

    async def list_for_project(self, project_id: uuid.UUID) -> list[ExcelWorkbook]:
        rows = await self.session.execute(
            select(ExcelWorkbook).where(ExcelWorkbook.project_id == project_id).order_by(ExcelWorkbook.created_at.desc())
        )
        return list(rows.scalars())

    async def update_status(self, wb: ExcelWorkbook, status: str, last_result: dict[str, Any] | None = None) -> ExcelWorkbook:
        wb.status = status
        if last_result is not None:
            wb.last_result = last_result
        await self.session.commit()
        await self.session.refresh(wb)
        return wb

    async def update_content(self, wb: ExcelWorkbook, *, spec: dict, sheet_names: list[str], status: str,
                              last_result: dict[str, Any], bump_version: bool = False, title: str | None = None) -> ExcelWorkbook:
        wb.spec = spec
        wb.sheet_names = sheet_names
        wb.status = status
        wb.last_result = last_result
        if title is not None:
            wb.title = title[:200]
        if bump_version:
            wb.version += 1
        await self.session.commit()
        await self.session.refresh(wb)
        return wb
