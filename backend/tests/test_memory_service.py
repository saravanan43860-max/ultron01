import uuid

import pytest

from app.core.errors import InvalidRequestError, NotFoundError
from app.core.json_safety import JsonDataError
from app.core.memory_types import MemoryType
from app.repositories.chat_repo import ConversationRepository
from app.repositories.memory_repo import MemoryRepository
from app.repositories.project_repo import ProjectRepository
from app.schemas.memory import MemoryCreate, MemoryUpdate
from app.services.memory_service import MemoryService, ProjectContextService


async def _project(factory, name="Memory project"):
    async with factory() as session:
        return await ProjectRepository(session).create(name, "general")


async def test_memory_repository_project_and_conversation_queries(db_factory):
    project = await _project(db_factory)
    async with db_factory() as session:
        conversation = await ConversationRepository(session).create(project.id, "Memory conversation")
        repo = MemoryRepository(session)
        memory = await repo.create(
            project_id=project.id,
            conversation_id=conversation.id,
            memory_type=MemoryType.FACT,
            content="The project uses Python.",
            metadata={"source": "user"},
            importance=3,
        )
        assert (await repo.get_for_project(project.id, memory.id)).content == "The project uses Python."
        assert await repo.get_for_project(uuid.uuid4(), memory.id) is None
        assert [item.id for item in await repo.list_for_project(project.id)] == [memory.id]
        assert [item.id for item in await repo.list_for_conversation(project.id, conversation.id)] == [memory.id]


async def test_memory_service_crud_and_conversation_scope(db_factory):
    project = await _project(db_factory)
    other_project = await _project(db_factory, "Other project")
    async with db_factory() as session:
        conversation = await ConversationRepository(session).create(project.id, "Conversation")
        foreign_conversation = await ConversationRepository(session).create(other_project.id, "Foreign conversation")
        service = MemoryService(session)

        with pytest.raises(NotFoundError, match="Conversation not found"):
            await service.create(
                project.id,
                MemoryCreate(memory_type=MemoryType.FACT, content="cross-project", conversation_id=foreign_conversation.id),
            )
        item = await service.create(
            project.id,
            MemoryCreate(
                memory_type=MemoryType.USER_PREFERENCE,
                content="Prefer concise answers.",
                conversation_id=conversation.id,
                metadata={"source": "user"},
                importance=4,
            ),
        )
        assert await service.list_for_project(other_project.id) == []
        assert [m.id for m in await service.list_for_conversation(project.id, conversation.id)] == [item.id]
        updated = await service.update(
            project.id,
            item.id,
            MemoryUpdate(memory_type=MemoryType.INSTRUCTION, content="Keep answers concise.", importance=5),
        )
        assert updated.memory_type is MemoryType.INSTRUCTION
        assert updated.content == "Keep answers concise."
        assert updated.importance == 5
        assert updated.updated_at >= item.updated_at
        await service.update(project.id, item.id, MemoryUpdate(conversation_id=None))
        assert (await service.get(project.id, item.id)).conversation_id is None
        await service.delete(project.id, item.id)
        with pytest.raises(NotFoundError, match="Memory not found"):
            await service.get(project.id, item.id)


async def test_memory_service_enforces_project_isolation_for_ids(db_factory):
    first = await _project(db_factory, "First")
    second = await _project(db_factory, "Second")
    async with db_factory() as session:
        service = MemoryService(session)
        item = await service.create(first.id, MemoryCreate(memory_type=MemoryType.FACT, content="private to first"))
        with pytest.raises(NotFoundError, match="Memory not found"):
            await service.get(second.id, item.id)
        with pytest.raises(NotFoundError, match="Memory not found"):
            await service.update(second.id, item.id, MemoryUpdate(content="attempted cross-project update"))
        with pytest.raises(NotFoundError, match="Memory not found"):
            await service.delete(second.id, item.id)
        assert (await service.get(first.id, item.id)).content == "private to first"


async def test_project_context_isolated_and_preserves_other_state(db_factory):
    first = await _project(db_factory, "First")
    second = await _project(db_factory, "Second")
    async with db_factory() as session:
        repo = ProjectRepository(session)
        project = await repo.get(first.id)
        await repo.update_state(project, {"website": {"workspace_id": "abc"}})
        service = ProjectContextService(session)
        assert await service.get(first.id) == {}
        assert await service.update(first.id, {"audience": "designers", "style": ["minimal"]}) == {
            "audience": "designers",
            "style": ["minimal"],
        }
        assert await service.get(second.id) == {}
        refreshed = await repo.get(first.id)
        assert refreshed.state["website"] == {"workspace_id": "abc"}
        assert refreshed.state["context"]["audience"] == "designers"


async def test_project_context_rejects_oversize_and_non_json_state_without_persisting(db_factory):
    project = await _project(db_factory)
    async with db_factory() as session:
        service = ProjectContextService(session)
        with pytest.raises(InvalidRequestError, match="byte limit"):
            await service.update(project.id, {"large": "x" * 70_000})
        refreshed = await ProjectRepository(session).get(project.id)
        assert refreshed.state == {}

        with pytest.raises(JsonDataError, match="not JSON-serializable"):
            await ProjectRepository(session).update_state(refreshed, {"bad": object()})
        refreshed = await ProjectRepository(session).get(project.id)
        assert refreshed.state == {}


async def test_memory_service_rejects_missing_project_and_conversation(db_factory):
    async with db_factory() as session:
        service = MemoryService(session)
        missing_project = uuid.uuid4()
        with pytest.raises(NotFoundError, match="Project not found"):
            await service.list_for_project(missing_project)

    project = await _project(db_factory)
    async with db_factory() as session:
        with pytest.raises(NotFoundError, match="Conversation not found"):
            await MemoryService(session).list_for_conversation(project.id, uuid.uuid4())
