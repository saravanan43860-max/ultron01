from __future__ import annotations

import logging
import uuid
from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.agents.orchestrator import Orchestrator
from app.agents.planner import PlanError
from app.agents.prompts import analysis_system, reply_system
from app.core.errors import NotFoundError, ProviderFailure
from app.providers import ChatMessage, LLMProvider, ProviderError
from app.repositories.chat_repo import ConversationRepository, MessageRepository
from app.repositories.project_repo import ProjectRepository
from app.schemas.chat import ChatEvent, ChatResponse, MessageOut
from app.schemas.understanding import RequestAnalysis

log = logging.getLogger("ultron.chat")


@dataclass
class ChatContext:
    project_id: uuid.UUID
    conversation_id: uuid.UUID
    project_name: str
    project_type: str
    project_state: dict[str, Any]
    history: list[ChatMessage]
    new_conversation: bool


def _error_event(code: str, message: str, retryable: bool, status_code: int = 502) -> ChatEvent:
    return ChatEvent(
        event="error",
        data={"success": False, "error_code": code, "message": message, "retryable": retryable, "status_code": status_code},
    )


class ChatService:
    def __init__(
        self,
        factory: async_sessionmaker[AsyncSession],
        provider: LLMProvider,
        orchestrator: Orchestrator,
        history_limit: int = 20,
    ) -> None:
        self.factory = factory
        self.provider = provider
        self.orchestrator = orchestrator
        self.history_limit = history_limit

    async def prepare(self, project_id: uuid.UUID, conversation_id: uuid.UUID | None, text: str) -> ChatContext:
        """Validate ownership, persist the user message. Raises before any streaming starts."""
        async with self.factory() as session:
            project = await ProjectRepository(session).get(project_id)
            if project is None:
                raise NotFoundError("Project not found.")
            convs, msgs = ConversationRepository(session), MessageRepository(session)
            new = conversation_id is None
            if new:
                conv = await convs.create(project_id, text.replace("\n", " ")[:60])
            else:
                conv = await convs.get(conversation_id)
                if conv is None or conv.project_id != project_id:
                    raise NotFoundError("Conversation not found.")
            await msgs.add(conv.id, "user", text)
            recent = await msgs.recent(conv.id, self.history_limit)
            history = [ChatMessage(m.role, m.content) for m in recent]
            while history and history[0].role != "user":  # providers require a user-first history
                history.pop(0)
            return ChatContext(project.id, conv.id, project.name, project.project_type, dict(project.state or {}), history, new)

    async def events(self, ctx: ChatContext) -> AsyncIterator[ChatEvent]:
        status = lambda m: ChatEvent(event="status", data={"message": m})  # noqa: E731
        try:
            yield ChatEvent(event="conversation", data={"conversation_id": str(ctx.conversation_id), "new": ctx.new_conversation})
            yield status("Understanding request...")
            analysis = await self.provider.structured(
                system=analysis_system(ctx.project_name, ctx.project_type, ctx.project_state),
                messages=ctx.history,
                schema=RequestAnalysis,
                name="submit_analysis",
                description="Submit the structured analysis of the user's latest request.",
            )
            yield ChatEvent(event="analysis", data=analysis.model_dump())

            run: dict[str, Any] | None = None
            if analysis.tasks and not analysis.needs_clarification:
                yield status("Planning...")
                yield status("Selecting tools...")
                async for event in self.orchestrator.execute(
                    analysis, project_id=ctx.project_id, conversation_id=ctx.conversation_id, project_state=ctx.project_state
                ):
                    if event.event == "run_completed":
                        run = event.data
                    yield event
            yield status("Responding...")

            parts: list[str] = []
            async for chunk in self.provider.stream(
                system=reply_system(ctx.project_name, ctx.project_type, ctx.project_state, analysis, run),
                messages=ctx.history,
            ):
                parts.append(chunk)
                yield ChatEvent(event="token", data={"text": chunk})
            reply = "".join(parts).strip()
            if not reply:
                raise ProviderError("PROVIDER_INVALID_RESPONSE", "The AI provider returned an empty response.", retryable=True)

            async with self.factory() as session:
                saved = await MessageRepository(session).add(
                    ctx.conversation_id,
                    "assistant",
                    reply,
                    {"analysis": analysis.model_dump(), "run": run, "provider": self.provider.name, "model": self.provider.model},
                )
            yield ChatEvent(event="done", data={"message_id": str(saved.id), "conversation_id": str(ctx.conversation_id)})
        except PlanError as exc:
            log.warning("Invalid plan: %s", exc)
            yield _error_event(exc.code, str(exc), False, 500)
        except ProviderError as exc:
            log.warning("Chat failed: %s", exc.code)
            yield _error_event(exc.code, exc.message, exc.retryable, exc.status_code)
        except Exception:
            log.exception("Unexpected chat failure")
            yield _error_event("INTERNAL_ERROR", "Something went wrong on the server.", True, 500)

    async def run(self, ctx: ChatContext) -> ChatResponse:
        """Non-streaming variant: consume the same event pipeline and return one response."""
        analysis: RequestAnalysis | None = None
        execution: dict[str, Any] | None = None
        message_id: uuid.UUID | None = None
        async for event in self.events(ctx):
            if event.event == "run_completed":
                execution = event.data
            elif event.event == "analysis":
                analysis = RequestAnalysis.model_validate(event.data)
            elif event.event == "done":
                message_id = uuid.UUID(event.data["message_id"])
            elif event.event == "error":
                d = event.data
                raise ProviderFailure(d["error_code"], d["message"], d["retryable"], d["status_code"])
        assert analysis is not None and message_id is not None
        async with self.factory() as session:
            msg = await MessageRepository(session).get(message_id)
        return ChatResponse(
            conversation_id=ctx.conversation_id, message=MessageOut.model_validate(msg), analysis=analysis, execution=execution
        )
