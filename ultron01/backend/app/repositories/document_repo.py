import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Document


class DocumentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, project_id: uuid.UUID, title: str, document_type: str, workspace_id: str, spec: dict) -> Document:
        doc = Document(project_id=project_id, title=title[:200], document_type=document_type, status="draft",
                        workspace_id=workspace_id, spec=spec, formats_generated=[], last_result={})
        self.session.add(doc)
        await self.session.commit()
        await self.session.refresh(doc)
        return doc

    async def get(self, document_id: uuid.UUID) -> Document | None:
        return await self.session.get(Document, document_id)

    async def get_for_project(self, project_id: uuid.UUID, document_id: uuid.UUID) -> Document | None:
        doc = await self.get(document_id)
        return doc if doc and doc.project_id == project_id else None

    async def list_for_project(self, project_id: uuid.UUID) -> list[Document]:
        rows = await self.session.execute(
            select(Document).where(Document.project_id == project_id).order_by(Document.created_at.desc())
        )
        return list(rows.scalars())

    async def update_status(self, doc: Document, status: str, last_result: dict[str, Any] | None = None) -> Document:
        doc.status = status
        if last_result is not None:
            doc.last_result = last_result
        await self.session.commit()
        await self.session.refresh(doc)
        return doc

    async def update_content(self, doc: Document, *, spec: dict, formats_generated: list[str], status: str,
                              last_result: dict[str, Any], bump_version: bool = False,
                              title: str | None = None, document_type: str | None = None) -> Document:
        doc.spec = spec
        doc.formats_generated = formats_generated
        doc.status = status
        doc.last_result = last_result
        if title is not None:
            doc.title = title[:200]
        if document_type is not None:
            doc.document_type = document_type
        if bump_version:
            doc.version += 1
        await self.session.commit()
        await self.session.refresh(doc)
        return doc
