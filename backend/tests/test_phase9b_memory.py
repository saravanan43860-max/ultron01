import uuid
from datetime import datetime, timedelta, timezone

import pytest

from app.core.errors import InvalidRequestError, NotFoundError
from app.core.memory_types import MemoryType
from app.repositories.chat_repo import ConversationRepository
from app.repositories.memory_repo import MemoryRepository
from app.repositories.project_repo import ProjectRepository
from app.services.memory_retrieval import (
    MEMORY_CONTEXT_MAX_CHARS,
    MemoryContextBuilder,
    MemoryRetrievalService,
)


async def _project(factory, name="P9B project"):
    async with factory() as session:
        return await ProjectRepository(session).create(name, "general")


async def test_retrieval_ranks_text_importance_and_recency_and_is_bounded(db_factory):
    project = await _project(db_factory)
    async with db_factory() as session:
        repository = MemoryRepository(session)
        older_text = await repository.create(
            project_id=project.id,
            conversation_id=None,
            memory_type=MemoryType.FACT,
            content="The codebase is written in Python.",
            metadata={},
            importance=1,
        )
        strong_text = await repository.create(
            project_id=project.id,
            conversation_id=None,
            memory_type=MemoryType.FACT,
            content="Python is the required runtime.",
            metadata={},
            importance=5,
        )
        important = await repository.create(
            project_id=project.id,
            conversation_id=None,
            memory_type=MemoryType.DECISION,
            content="The report must have a blue cover.",
            metadata={},
            importance=5,
        )
        old = await repository.create(
            project_id=project.id,
            conversation_id=None,
            memory_type=MemoryType.FACT,
            content="The old service is still used.",
            metadata={},
            importance=1,
        )
        strong_text.created_at = datetime.now(timezone.utc) - timedelta(days=1)
        old.created_at = datetime.now(timezone.utc) - timedelta(days=90)
        await session.commit()

        retrieval = MemoryRetrievalService(session, default_limit=3)
        ranked = await retrieval.retrieve(project.id, None, "Python runtime", limit=3)
        assert ranked[0].id == strong_text.id
        assert ranked[1].id == older_text.id
        no_query_ranked = await retrieval.retrieve(project.id, None, "", limit=3)
        assert no_query_ranked[0].id == important.id
        assert old.id not in {memory.id for memory in no_query_ranked}
        assert len(await retrieval.retrieve(project.id, None, "Python", limit=1)) == 1
        with pytest.raises(InvalidRequestError, match="limit must be between"):
            await retrieval.retrieve(project.id, None, "", limit=21)


async def test_retrieval_enforces_project_and_conversation_scopes(db_factory):
    project = await _project(db_factory, "Project A")
    other_project = await _project(db_factory, "Project B")
    async with db_factory() as session:
        conversations = ConversationRepository(session)
        current = await conversations.create(project.id, "Current")
        other = await conversations.create(project.id, "Other")
        foreign = await conversations.create(other_project.id, "Foreign")
        repo = MemoryRepository(session)

        async def create(project_id, conversation_id, content):
            return await repo.create(
                project_id=project_id,
                conversation_id=conversation_id,
                memory_type=MemoryType.FACT,
                content=content,
                metadata={},
                importance=3,
            )

        project_memory = await create(project.id, None, "project-wide requirement")
        current_memory = await create(project.id, current.id, "current conversation decision")
        await create(project.id, other.id, "other conversation secret")
        await create(other_project.id, foreign.id, "foreign project secret")

        retrieved = await MemoryRetrievalService(session).retrieve(project.id, current.id, "")
        assert {memory.id for memory in retrieved} == {project_memory.id, current_memory.id}
        with pytest.raises(NotFoundError, match="Conversation not found"):
            await MemoryRetrievalService(session).retrieve(project.id, foreign.id, "")
        with pytest.raises(NotFoundError, match="Project not found"):
            await MemoryRetrievalService(session).retrieve(uuid.uuid4(), None, "")


async def test_context_builder_is_empty_deduplicated_bounded_and_conversation_scoped(db_factory):
    project = await _project(db_factory)
    other_project = await _project(db_factory, "Other")
    async with db_factory() as session:
        conversation = await ConversationRepository(session).create(project.id, "Current")
        foreign_conversation = await ConversationRepository(session).create(other_project.id, "Foreign")
        builder = MemoryContextBuilder(session, retrieval_limit=20)
        assert await builder.build(project.id, conversation.id, "nothing relevant") == ""

        repo = MemoryRepository(session)
        duplicate = "  Prefer  compact   answers. "
        for content in (duplicate, duplicate, "x" * 10_000):
            await repo.create(
                project_id=project.id,
                conversation_id=None,
                memory_type=MemoryType.USER_PREFERENCE,
                content=content,
                metadata={},
                importance=5,
            )
        await repo.create(
            project_id=other_project.id,
            conversation_id=foreign_conversation.id,
            memory_type=MemoryType.FACT,
            content="must not leak",
            metadata={},
            importance=5,
        )
        context = await builder.build(project.id, conversation.id, "answers")
        assert len(context) <= MEMORY_CONTEXT_MAX_CHARS
        assert context.count("Prefer compact answers.") == 1
        assert "must not leak" not in context
        with pytest.raises(NotFoundError, match="Conversation not found"):
            await builder.build(project.id, foreign_conversation.id, "anything")


async def test_relevant_memory_api_and_invalid_project(client):
    import uuid

    project_id = (await client.post("/api/projects", json={"name": "API memory"})).json()["id"]
    created = await client.post(
        f"/api/projects/{project_id}/memories",
        json={"memory_type": "fact", "content": "The API uses deterministic retrieval."},
    )
    assert created.status_code == 201
    response = await client.get(
        f"/api/projects/{project_id}/memories/relevant",
        params={"query": "deterministic retrieval", "limit": 1},
    )
    assert response.status_code == 200
    assert [item["id"] for item in response.json()] == [created.json()["id"]]
    missing = await client.get(
        f"/api/projects/{uuid.uuid4()}/memories/relevant", params={"query": "anything"}
    )
    assert missing.status_code == 404
    invalid_limit = await client.get(
        f"/api/projects/{project_id}/memories/relevant", params={"query": "anything", "limit": 21}
    )
    assert invalid_limit.status_code == 422
