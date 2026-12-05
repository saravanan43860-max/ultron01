from pathlib import Path
import uuid

from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import func, select

from app.api.deps import get_provider
from app.core.errors import NotFoundError
from app.main import app
from app.models import Message
from app.repositories.chat_repo import ConversationRepository
from app.repositories.project_repo import ProjectRepository
from app.services.conversation_summary import (
    SUMMARY_INPUT_MAX_CHARS,
    ConversationSummaryService,
)


class FakeSummaryProvider:
    name = "fake"
    model = "summary-test"

    def __init__(self, *responses: str):
        self.responses = list(responses) or ["A concise summary."]
        self.calls = []

    async def complete(self, *, system, messages, max_tokens=None):
        self.calls.append({"system": system, "messages": list(messages), "max_tokens": max_tokens})
        return self.responses.pop(0) if len(self.responses) > 1 else self.responses[0]


async def _project_and_conversation(factory):
    async with factory() as session:
        project = await ProjectRepository(session).create("Summary project", "general")
        conversation = await ConversationRepository(session).create(project.id, "Summary conversation")
        return project, conversation


async def _add_messages(session, conversation_id, *contents):
    existing = await session.scalar(
        select(func.coalesce(func.max(Message.position), 0)).where(Message.conversation_id == conversation_id)
    )
    start = existing or 0
    session.add_all(
        [
            Message(
                conversation_id=conversation_id,
                role="user" if index % 2 == 0 else "assistant",
                content=content,
                position=start + index + 1,
                meta={},
            )
            for index, content in enumerate(contents)
        ]
    )
    await session.commit()


async def test_empty_short_and_duplicate_summaries_use_fake_provider_only(db_factory):
    provider = FakeSummaryProvider("The user requests a concise architecture summary.")
    project, conversation = await _project_and_conversation(db_factory)
    async with db_factory() as session:
        service = ConversationSummaryService(session, provider)
        empty = await service.summarize(project.id, conversation.id)
        assert empty.summary == "" and not empty.current and not empty.updated
        assert provider.calls == []

        await _add_messages(session, conversation.id, "Please keep answers concise.")
        summary = await service.summarize(project.id, conversation.id)
        assert summary.summary == "The user requests a concise architecture summary."
        assert summary.updated and summary.current
        assert len(provider.calls) == 1
        assert provider.calls[0]["max_tokens"] == 800
        assert "Please keep answers concise." in provider.calls[0]["messages"][-1].content

        reused = await service.summarize(project.id, conversation.id)
        assert not reused.updated and reused.summary == summary.summary
        assert len(provider.calls) == 1
        stored = await service.get(project.id, conversation.id)
        assert stored.current and stored.summary == summary.summary


async def test_changed_conversation_is_summarized_incrementally(db_factory):
    provider = FakeSummaryProvider("First summary.", "Updated summary with the decision.")
    project, conversation = await _project_and_conversation(db_factory)
    async with db_factory() as session:
        service = ConversationSummaryService(session, provider)
        await _add_messages(session, conversation.id, "We are designing a dashboard.")
        first = await service.summarize(project.id, conversation.id)
        await _add_messages(session, conversation.id, "Use a blue theme.", "That decision is recorded.")
        second = await service.summarize(project.id, conversation.id)

        assert second.updated and second.summary == "Updated summary with the decision."
        assert "Earlier summary:\nFirst summary." in provider.calls[1]["messages"][0].content
        assert "We are designing a dashboard." not in provider.calls[1]["messages"][-1].content
        assert "Use a blue theme." in provider.calls[1]["messages"][-1].content
        assert second.summarized_through_position > first.summarized_through_position
        assert second.source_truncated is False


async def test_long_conversation_summary_input_is_bounded_and_marks_truncation(db_factory):
    provider = FakeSummaryProvider("Bounded summary.")
    project, conversation = await _project_and_conversation(db_factory)
    async with db_factory() as session:
        await _add_messages(session, conversation.id, *(f"Turn {i}: " + "x" * 400 for i in range(205)))
        result = await ConversationSummaryService(session, provider).summarize(project.id, conversation.id)

        source = provider.calls[0]["messages"][-1].content
        assert len(source) <= SUMMARY_INPUT_MAX_CHARS + 100
        assert result.source_truncated
        assert result.summarized_through_position == 205
        assert "Turn 204" in source
        assert "Turn 0:" not in source


async def test_summary_is_project_and_conversation_isolated(db_factory):
    project, conversation = await _project_and_conversation(db_factory)
    other_project, _ = await _project_and_conversation(db_factory)
    provider = FakeSummaryProvider()
    async with db_factory() as session:
        service = ConversationSummaryService(session, provider)
        try:
            await service.get(other_project.id, conversation.id)
        except NotFoundError as exc:
            assert "Conversation not found" in str(exc)
        else:
            raise AssertionError("A conversation from another project must not be accessible.")
        try:
            await service.get(uuid.uuid4(), conversation.id)
        except NotFoundError as exc:
            assert "Project not found" in str(exc)
        else:
            raise AssertionError("A missing project must not be accessible.")
        assert provider.calls == []


async def test_summary_api_uses_provider_override_and_rejects_cross_project(client, db_factory):
    project_id = (await client.post("/api/projects", json={"name": "API summary"})).json()["id"]
    other_project_id = (await client.post("/api/projects", json={"name": "Other API summary"})).json()["id"]
    async with db_factory() as session:
        conversation = await ConversationRepository(session).create(uuid.UUID(project_id), "API conversation")
        await _add_messages(session, conversation.id, "Remember that the deadline is Friday.")

    provider = FakeSummaryProvider("The deadline is Friday.")
    app.dependency_overrides[get_provider] = lambda: provider
    try:
        response = await client.post(
            f"/api/projects/{project_id}/conversations/{conversation.id}/summary"
        )
        assert response.status_code == 200
        assert response.json()["summary"] == "The deadline is Friday."
        assert response.json()["updated"] is True
        read = await client.get(
            f"/api/projects/{project_id}/conversations/{conversation.id}/summary"
        )
        assert read.status_code == 200 and read.json()["current"] is True
        cross_project = await client.get(
            f"/api/projects/{other_project_id}/conversations/{conversation.id}/summary"
        )
        assert cross_project.status_code == 404
        assert len(provider.calls) == 1
    finally:
        app.dependency_overrides.pop(get_provider, None)


def test_phase9b_schema_remains_and_phase9f_is_current_migration_head():
    backend_root = Path(__file__).resolve().parents[1]
    config = Config(str(backend_root / "alembic.ini"))
    config.set_main_option("script_location", str(backend_root / "alembic"))
    scripts = ScriptDirectory.from_config(config)
    assert scripts.get_heads() == ["f3c8b19d6a24"]
    phase9c = scripts.get_revision("d3a9c6f10b42")
    assert phase9c is not None
    assert phase9c.down_revision == "9a2f14c6d801"
    assert scripts.get_revision(phase9c.down_revision) is not None
    phase9e = scripts.get_revision("e1b7a4c93d20")
    assert phase9e is not None
    assert phase9e.down_revision == "d3a9c6f10b42"
    phase9f = scripts.get_revision("f3c8b19d6a24")
    assert phase9f is not None
    assert phase9f.down_revision == "e1b7a4c93d20"
