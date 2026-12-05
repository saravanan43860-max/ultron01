from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.memory_types import MemoryType
from app.models import Memory


class MemoryRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(
        self,
        *,
        project_id: uuid.UUID,
        conversation_id: uuid.UUID | None,
        memory_type: MemoryType,
        content: str,
        metadata: dict[str, Any],
        importance: int | None,
    ) -> Memory:
        memory = Memory(
            project_id=project_id,
            conversation_id=conversation_id,
            memory_type=memory_type,
            content=content,
            metadata_json=metadata,
            importance=importance,
        )
        self.session.add(memory)
        await self.session.commit()
        await self.session.refresh(memory)
        return memory

    async def get_for_project(self, project_id: uuid.UUID, memory_id: uuid.UUID) -> Memory | None:
        return await self.session.scalar(
            select(Memory).where(Memory.project_id == project_id, Memory.id == memory_id)
        )

    async def list_for_project(self, project_id: uuid.UUID) -> list[Memory]:
        rows = await self.session.scalars(
            select(Memory).where(Memory.project_id == project_id).order_by(Memory.created_at.desc(), Memory.id)
        )
        return list(rows)

    async def list_for_conversation(self, project_id: uuid.UUID, conversation_id: uuid.UUID) -> list[Memory]:
        rows = await self.session.scalars(
            select(Memory)
            .where(Memory.project_id == project_id, Memory.conversation_id == conversation_id)
            .order_by(Memory.created_at.desc(), Memory.id)
        )
        return list(rows)

    async def retrieval_candidates(
        self, project_id: uuid.UUID, conversation_id: uuid.UUID | None, limit: int
    ) -> list[Memory]:
        scope = Memory.conversation_id.is_(None)
        if conversation_id is not None:
            scope = or_(scope, Memory.conversation_id == conversation_id)
        rows = await self.session.scalars(
            select(Memory)
            .where(Memory.project_id == project_id, scope)
            .order_by(Memory.importance.desc().nulls_last(), Memory.created_at.desc(), Memory.id)
            .limit(limit)
        )
        return list(rows)

    async def update(self, memory: Memory, changes: dict[str, Any]) -> Memory:
        for field, value in changes.items():
            setattr(memory, "metadata_json" if field == "metadata" else field, value)
        await self.session.commit()
        await self.session.refresh(memory)
        return memory

    async def delete(self, memory: Memory) -> None:
        await self.session.delete(memory)
        await self.session.commit()
