from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Conversation, Message


class ConversationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, project_id: uuid.UUID, title: str) -> Conversation:
        conv = Conversation(project_id=project_id, title=title[:200])
        self.session.add(conv)
        await self.session.commit()
        await self.session.refresh(conv)
        return conv

    async def get(self, conversation_id: uuid.UUID) -> Conversation | None:
        return await self.session.get(Conversation, conversation_id)

    async def list_for_project(self, project_id: uuid.UUID) -> list[Conversation]:
        result = await self.session.execute(
            select(Conversation).where(Conversation.project_id == project_id).order_by(Conversation.created_at.desc())
        )
        return list(result.scalars())


class MessageRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add(self, conversation_id: uuid.UUID, role: str, content: str, meta: dict | None = None) -> Message:
        last = await self.session.scalar(
            select(func.coalesce(func.max(Message.position), 0)).where(Message.conversation_id == conversation_id)
        )
        msg = Message(conversation_id=conversation_id, role=role, content=content, position=(last or 0) + 1, meta=meta or {})
        self.session.add(msg)
        await self.session.commit()
        await self.session.refresh(msg)
        return msg

    async def get(self, message_id: uuid.UUID) -> Message | None:
        return await self.session.get(Message, message_id)

    async def list(self, conversation_id: uuid.UUID) -> list[Message]:
        result = await self.session.execute(
            select(Message).where(Message.conversation_id == conversation_id).order_by(Message.position)
        )
        return list(result.scalars())

    async def recent(self, conversation_id: uuid.UUID, limit: int) -> list[Message]:
        result = await self.session.execute(
            select(Message).where(Message.conversation_id == conversation_id).order_by(Message.position.desc()).limit(limit)
        )
        return list(reversed(list(result.scalars())))

    async def latest_position(self, conversation_id: uuid.UUID) -> int:
        return await self.session.scalar(
            select(func.coalesce(func.max(Message.position), 0)).where(Message.conversation_id == conversation_id)
        ) or 0

    async def summary_messages(
        self, conversation_id: uuid.UUID, after_position: int, limit: int
    ) -> tuple[list[Message], bool]:
        result = await self.session.scalars(
            select(Message)
            .where(Message.conversation_id == conversation_id, Message.position > after_position)
            .order_by(Message.position.desc())
            .limit(limit + 1)
        )
        rows = list(result)
        truncated = len(rows) > limit
        return list(reversed(rows[:limit])), truncated
