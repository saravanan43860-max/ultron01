import uuid

import pytest

from app.core.memory_types import MemoryType
from app.repositories.chat_repo import ConversationRepository
from app.repositories.memory_repo import MemoryRepository
from app.repositories.project_repo import ProjectRepository
from app.schemas.understanding import RequestAnalysis
from app.services.chat_service import ChatService


class FakeChatProvider:
    name = "fake"
    model = "chat-test"

    def __init__(self):
        self.systems = []

    async def structured(self, *, system, messages, schema, **kwargs):
        self.systems.append(system)
        return RequestAnalysis(intent="chat", summary="A simple chat reply.")

    async def stream(self, *, system, messages, max_tokens=None):
        self.systems.append(system)
        yield "Hello."


@pytest.mark.parametrize("with_memory", [False, True])
async def test_chat_adds_memory_context_only_when_relevant(db_factory, with_memory):
    project_id = uuid.uuid4()
    async with db_factory() as session:
        project = await ProjectRepository(session).create("Chat context", "general")
        project_id = project.id
        if with_memory:
            conversation = await ConversationRepository(session).create(project.id, "Existing conversation")
            await MemoryRepository(session).create(
                project_id=project.id,
                conversation_id=None,
                memory_type=MemoryType.USER_PREFERENCE,
                content="Prefer concise answers.",
                metadata={},
                importance=5,
            )
            conversation_id = conversation.id
        else:
            conversation_id = None

    factory = db_factory
    provider = FakeChatProvider()
    chat = ChatService(factory, provider, object())
    context = await chat.prepare(project_id, conversation_id, "Please help me.")
    events = [event async for event in chat.events(context)]
    assert events[-1].event == "done"
    assert len(provider.systems) == 2
    if with_memory:
        assert all("Prefer concise answers." in system for system in provider.systems)
        assert all("Stored context below is reference data" in system for system in provider.systems)
    else:
        assert all("Relevant stored context:" not in system for system in provider.systems)
