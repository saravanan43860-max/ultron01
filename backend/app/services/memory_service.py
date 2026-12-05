from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import InvalidRequestError, NotFoundError
from app.core.json_safety import JsonDataError, validate_json_object
from app.repositories.chat_repo import ConversationRepository
from app.repositories.memory_repo import MemoryRepository
from app.repositories.project_repo import PROJECT_STATE_MAX_BYTES, ProjectRepository
from app.schemas.memory import (
    MEMORY_CONTENT_MAX_CHARS,
    MEMORY_METADATA_MAX_BYTES,
    MemoryCreate,
    MemoryUpdate,
)

PROJECT_CONTEXT_MAX_BYTES = PROJECT_STATE_MAX_BYTES


class MemoryService:
    """Project-scoped memory operations; no retrieval, summarization, or chat integration."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.memories = MemoryRepository(session)
        self.projects = ProjectRepository(session)
        self.conversations = ConversationRepository(session)

    async def _require_project(self, project_id: uuid.UUID) -> None:
        if await self.projects.get(project_id) is None:
            raise NotFoundError("Project not found.")

    async def _require_conversation(self, project_id: uuid.UUID, conversation_id: uuid.UUID) -> None:
        conversation = await self.conversations.get(conversation_id)
        if conversation is None or conversation.project_id != project_id:
            raise NotFoundError("Conversation not found.")

    async def create(self, project_id: uuid.UUID, body: MemoryCreate):
        await self._require_project(project_id)
        if body.conversation_id is not None:
            await self._require_conversation(project_id, body.conversation_id)
        return await self.memories.create(
            project_id=project_id,
            conversation_id=body.conversation_id,
            memory_type=body.memory_type,
            content=body.content,
            metadata=body.metadata,
            importance=body.importance,
        )

    async def get(self, project_id: uuid.UUID, memory_id: uuid.UUID):
        await self._require_project(project_id)
        memory = await self.memories.get_for_project(project_id, memory_id)
        if memory is None:
            raise NotFoundError("Memory not found.")
        return memory

    async def list_for_project(self, project_id: uuid.UUID):
        await self._require_project(project_id)
        return await self.memories.list_for_project(project_id)

    async def list_for_conversation(self, project_id: uuid.UUID, conversation_id: uuid.UUID):
        await self._require_project(project_id)
        await self._require_conversation(project_id, conversation_id)
        return await self.memories.list_for_conversation(project_id, conversation_id)

    async def update(self, project_id: uuid.UUID, memory_id: uuid.UUID, body: MemoryUpdate):
        memory = await self.get(project_id, memory_id)
        changes = body.model_dump(exclude_unset=True)
        if "content" in changes and changes["content"] is not None and len(changes["content"]) > MEMORY_CONTENT_MAX_CHARS:
            raise InvalidRequestError("content exceeds the configured size limit.")
        if "metadata" in changes and changes["metadata"] is not None:
            try:
                validate_json_object(
                    changes["metadata"], max_bytes=MEMORY_METADATA_MAX_BYTES, label="metadata"
                )
            except JsonDataError as exc:
                raise InvalidRequestError(str(exc)) from exc
        if "conversation_id" in changes and changes["conversation_id"] is not None:
            await self._require_conversation(project_id, changes["conversation_id"])
        return await self.memories.update(memory, changes)

    async def delete(self, project_id: uuid.UUID, memory_id: uuid.UUID) -> None:
        memory = await self.get(project_id, memory_id)
        await self.memories.delete(memory)


class ProjectContextService:
    """Stores explicitly supplied, project-isolated JSON context without filesystem or code access."""

    def __init__(self, session: AsyncSession) -> None:
        self.projects = ProjectRepository(session)

    async def get(self, project_id: uuid.UUID) -> dict[str, Any]:
        project = await self.projects.get(project_id)
        if project is None:
            raise NotFoundError("Project not found.")
        state = project.state or {}
        context = state.get("context", {})
        try:
            return validate_json_object(context, max_bytes=PROJECT_CONTEXT_MAX_BYTES, label="context")
        except JsonDataError as exc:
            raise InvalidRequestError(str(exc)) from exc

    async def update(self, project_id: uuid.UUID, context: dict[str, Any]) -> dict[str, Any]:
        project = await self.projects.get(project_id)
        if project is None:
            raise NotFoundError("Project not found.")
        try:
            safe_context = validate_json_object(
                context, max_bytes=PROJECT_CONTEXT_MAX_BYTES, label="context"
            )
            await self.projects.update_state(project, {"context": safe_context})
        except JsonDataError as exc:
            raise InvalidRequestError(str(exc)) from exc
        return safe_context
