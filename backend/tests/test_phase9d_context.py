import json
import uuid

import pytest

from app.core.artifact_types import ArtifactType
from app.core.memory_types import MemoryType
from app.repositories.artifact_repo import ArtifactRepository
from app.repositories.chat_repo import ConversationRepository
from app.repositories.memory_repo import MemoryRepository
from app.repositories.project_repo import ProjectRepository
from app.schemas.chat import ChatEvent
from app.schemas.artifact import ArtifactCreate
from app.schemas.understanding import RequestAnalysis
from app.services.artifact_service import ArtifactService
from app.services.chat_service import ChatService
from app.services.conversation_context import (
    CONVERSATION_CONTEXT_ARTIFACT_LIMIT,
    CONVERSATION_CONTEXT_MAX_CHARS,
    ConversationContextBuilder,
)
from app.services.workspace import WorkspaceManager


class FakeProvider:
    name = "phase9d-fake"
    model = "test-only"

    def __init__(self):
        self.systems = []

    async def structured(self, *, system, messages, schema, **kwargs):
        self.systems.append(system)
        return RequestAnalysis(
            intent="modify",
            summary="Update the report.",
            tasks=[{"id": "t1", "kind": "pdf", "title": "Update report"}],
        )

    async def stream(self, *, system, messages, max_tokens=None):
        self.systems.append(system)
        yield "Done."


class CapturingOrchestrator:
    def __init__(self):
        self.project_state = None

    async def execute(self, analysis, *, project_id, conversation_id, project_state=None):
        self.project_state = project_state
        yield ChatEvent(event="run_completed", data={"total": 1, "succeeded": 1})


async def _project_and_conversations(factory):
    async with factory() as session:
        project = await ProjectRepository(session).create("Phase 9D", "general")
        conversations = ConversationRepository(session)
        current = await conversations.create(project.id, "Current")
        other = await conversations.create(project.id, "Other")
        return project, current, other


async def test_context_builder_assembles_project_memory_summary_artifact_and_request(db_factory, tmp_path):
    project, current, other = await _project_and_conversations(db_factory)
    async with db_factory() as session:
        projects = ProjectRepository(session)
        stored_project = await projects.get(project.id)
        await projects.update_state(
            stored_project,
            {
                "context": {"audience": "Blue report readers"},
                "conversation_summaries": {
                    str(current.id): {
                        "summary": "Current conversation decided to update the blue report.",
                        "summarized_through_position": 2,
                        "source_truncated": False,
                    },
                    str(other.id): {"summary": "FOREIGN CONVERSATION SECRET"},
                },
            },
        )
        memories = MemoryRepository(session)
        first = await memories.create(
            project_id=project.id,
            conversation_id=current.id,
            memory_type=MemoryType.DECISION,
            content="Use the blue report template.",
            metadata={},
            importance=5,
        )
        await memories.create(
            project_id=project.id,
            conversation_id=current.id,
            memory_type=MemoryType.FACT,
            content="  Use the blue   report template. ",
            metadata={},
            importance=4,
        )
        await memories.create(
            project_id=project.id,
            conversation_id=other.id,
            memory_type=MemoryType.FACT,
            content="FOREIGN MEMORY SECRET blue report",
            metadata={},
            importance=5,
        )
        workspace = WorkspaceManager(tmp_path, max_files=20, max_file_size=100_000)
        await ArtifactService(session, workspace).create(
            project.id,
            ArtifactCreate(
                name="Blue report PDF",
                artifact_type=ArtifactType.PDF,
                location="report.pdf",
                metadata={"status": "ready"},
            ),
        )
        foreign_project = await ProjectRepository(session).create("Different project", "general")
        await ArtifactRepository(session).create(
            project_id=foreign_project.id,
            name="Blue report from another project",
            artifact_type=ArtifactType.PDF,
            workspace_id=uuid.uuid4().hex,
            location="versions/1/private.pdf",
            metadata={"status": "private"},
        )
        assembled = await ConversationContextBuilder(session).build(
            project.id, current.id, "Please update the blue report."
        )

        assert assembled.tool_context["project_context"] == {"audience": "Blue report readers"}
        assert assembled.tool_context["conversation_summary"].startswith("Current conversation")
        assert [memory["content"] for memory in assembled.tool_context["memories"]] == [
            "Use the blue report template."
        ]
        assert len(assembled.tool_context["artifacts"]) == 1
        assert assembled.tool_context["artifacts"][0]["name"] == "Blue report PDF"
        assert assembled.tool_context["current_user_message"] == "Please update the blue report."
        assert "FOREIGN CONVERSATION SECRET" not in assembled.prompt_context
        assert "FOREIGN MEMORY SECRET" not in assembled.prompt_context
        assert assembled.prompt_context.count("Use the blue report template.") == 1
        assert "Blue report readers" not in [memory["content"] for memory in assembled.tool_context["memories"]]
        assert "Blue report PDF" in assembled.prompt_context
        assert len(assembled.prompt_context) <= CONVERSATION_CONTEXT_MAX_CHARS
        assert first.project_id == project.id


async def test_context_builder_empty_context_is_safe_and_preserves_current_message(db_factory):
    project, current, _ = await _project_and_conversations(db_factory)
    async with db_factory() as session:
        assembled = await ConversationContextBuilder(session).build(
            project.id, current.id, "A request with no stored context."
        )
        assert assembled.prompt_context == ""
        assert assembled.tool_context == {
            "project_context": {},
            "conversation_summary": "",
            "memories": [],
            "artifacts": [],
            "current_user_message": "A request with no stored context.",
        }


async def test_context_builder_caps_artifact_count_and_final_reference_context(db_factory, tmp_path):
    project, current, _ = await _project_and_conversations(db_factory)
    async with db_factory() as session:
        repository = ArtifactRepository(session)
        for index in range(CONVERSATION_CONTEXT_ARTIFACT_LIMIT + 8):
            await repository.create(
                project_id=project.id,
                name=f"Blue report {index}",
                artifact_type=ArtifactType.PDF,
                workspace_id=uuid.uuid4().hex,
                location=f"versions/1/report-{index}.pdf",
                metadata={"description": "blue report " + "details " * 500},
            )
        assembled = await ConversationContextBuilder(session).build(project.id, current.id, "blue report")
        assert len(assembled.tool_context["artifacts"]) == CONVERSATION_CONTEXT_ARTIFACT_LIMIT
        assert len(assembled.prompt_context) <= CONVERSATION_CONTEXT_MAX_CHARS
        assert all(
            len(json.dumps(artifact["metadata"], ensure_ascii=False)) <= 1_100
            for artifact in assembled.tool_context["artifacts"]
        )


async def test_chat_passes_assembled_context_to_existing_orchestrator_and_prompts(db_factory, tmp_path):
    project, current, _ = await _project_and_conversations(db_factory)
    async with db_factory() as session:
        await ProjectRepository(session).update_state(
            await ProjectRepository(session).get(project.id),
            {
                "context": {"brand": "Bluebird"},
                "conversation_summaries": {
                    str(current.id): {
                        "summary": "The current conversation is about a blue report.",
                        "summarized_through_position": 0,
                    }
                },
            },
        )
        await MemoryRepository(session).create(
            project_id=project.id,
            conversation_id=current.id,
            memory_type=MemoryType.INSTRUCTION,
            content="Preserve the blue branding.",
            metadata={},
            importance=5,
        )
        await ArtifactService(
            session, WorkspaceManager(tmp_path, max_files=20, max_file_size=100_000)
        ).create(
            project.id,
            ArtifactCreate(
                name="Blue report",
                artifact_type="pdf",
                location="report.pdf",
                metadata={"brand": "Bluebird"},
            ),
        )

    provider = FakeProvider()
    orchestrator = CapturingOrchestrator()
    chat = ChatService(db_factory, provider, orchestrator)
    context = await chat.prepare(project.id, current.id, "Modify the blue report.")
    events = [event async for event in chat.events(context)]
    assert events[-1].event == "done"
    assert "Preserve the blue branding." in provider.systems[0]
    assert "The current conversation is about a blue report." in provider.systems[0]
    assert "Bluebird" in provider.systems[0]
    assert "Blue report" in provider.systems[0]
    assert "Modify the blue report." in orchestrator.project_state["phase9d_context"]["current_user_message"]
    assert "Preserve the blue branding." in json.dumps(orchestrator.project_state["phase9d_context"])
    assert orchestrator.project_state["context"] == {"brand": "Bluebird"}


async def test_chat_does_not_leak_another_conversations_summary_to_prompt(db_factory):
    project, current, other = await _project_and_conversations(db_factory)
    async with db_factory() as session:
        await ProjectRepository(session).update_state(
            await ProjectRepository(session).get(project.id),
            {
                "conversation_summaries": {
                    str(other.id): {
                        "summary": "PRIVATE SUMMARY OF ANOTHER CONVERSATION",
                        "summarized_through_position": 1,
                    }
                }
            },
        )
    provider = FakeProvider()
    chat = ChatService(db_factory, provider, CapturingOrchestrator())
    context = await chat.prepare(project.id, current.id, "Please update the report.")
    assert "PRIVATE SUMMARY OF ANOTHER CONVERSATION" not in context.memory_context
    events = [event async for event in chat.events(context)]
    assert events[-1].event == "done"
    assert all("PRIVATE SUMMARY OF ANOTHER CONVERSATION" not in prompt for prompt in provider.systems)


async def test_context_builder_rejects_missing_and_cross_project_ids(db_factory):
    project, current, _ = await _project_and_conversations(db_factory)
    foreign_project, foreign_conversation, _ = await _project_and_conversations(db_factory)
    from app.core.errors import NotFoundError

    async with db_factory() as session:
        builder = ConversationContextBuilder(session)
        with pytest.raises(NotFoundError, match="Project not found"):
            await builder.build(uuid.uuid4(), current.id, "request")
        with pytest.raises(NotFoundError, match="Conversation not found"):
            await builder.build(project.id, foreign_conversation.id, "request")
        with pytest.raises(NotFoundError, match="Conversation not found"):
            await builder.build(foreign_project.id, current.id, "request")
