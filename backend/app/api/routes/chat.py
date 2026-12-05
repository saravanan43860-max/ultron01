import uuid

from fastapi import APIRouter, Depends, Header, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_chat_service, get_provider
from app.api.security import AuthenticationRequiredError, authorize_conversation, authorize_project_request
from app.core.config import get_settings
from app.core.errors import NotFoundError
from app.db.session import get_session
from app.repositories.chat_repo import ConversationRepository, MessageRepository
from app.repositories.project_repo import ProjectRepository
from app.providers import LLMProvider
from app.schemas.chat import ChatRequest, ChatResponse, ConversationOut, MessageOut
from app.schemas.conversation_summary import ConversationSummaryOut
from app.services.chat_service import ChatService
from app.services.conversation_summary import ConversationSummaryService

router = APIRouter(tags=["chat"])


async def _require_chat_project_access(
    body: ChatRequest,
    request: Request,
    authorization: str | None = Header(default=None),
    session: AsyncSession = Depends(get_session),
) -> None:
    if not get_settings().production_auth_enabled:
        return
    if await authorize_project_request(
        body.project_id,
        authorization,
        request.cookies.get("ultron_project_session"),
        request.headers.get("origin"),
        request.method,
        session,
    ) is None:
        raise AuthenticationRequiredError("A valid project bearer token is required.")


@router.post("/chat", response_model=ChatResponse, dependencies=[Depends(_require_chat_project_access)])
async def chat(body: ChatRequest, service: ChatService = Depends(get_chat_service)):
    ctx = await service.prepare(body.project_id, body.conversation_id, body.message)
    return await service.run(ctx)


@router.post("/chat/stream", dependencies=[Depends(_require_chat_project_access)])
async def chat_stream(body: ChatRequest, service: ChatService = Depends(get_chat_service)):
    """Server-sent events: conversation, status, analysis, token, done | error."""
    ctx = await service.prepare(body.project_id, body.conversation_id, body.message)

    async def gen():
        async for event in service.events(ctx):
            yield event.sse()

    return StreamingResponse(
        gen(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/projects/{project_id}/conversations", response_model=list[ConversationOut])
async def list_conversations(project_id: uuid.UUID, session: AsyncSession = Depends(get_session)):
    if await ProjectRepository(session).get(project_id) is None:
        raise NotFoundError("Project not found.")
    return await ConversationRepository(session).list_for_project(project_id)


@router.get("/conversations/{conversation_id}/messages", response_model=list[MessageOut])
async def list_messages(
    conversation_id: uuid.UUID,
    request: Request,
    session: AsyncSession = Depends(get_session),
    authorization: str | None = Header(default=None),
):
    if await authorize_conversation(
        conversation_id,
        authorization,
        session,
        request.cookies.get("ultron_project_session"),
        request.headers.get("origin"),
        request.method,
    ) is None:
        raise NotFoundError("Conversation not found.")
    return await MessageRepository(session).list(conversation_id)


@router.get(
    "/projects/{project_id}/conversations/{conversation_id}/summary",
    response_model=ConversationSummaryOut,
)
async def get_conversation_summary(
    project_id: uuid.UUID,
    conversation_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
):
    return await ConversationSummaryService(session).get(project_id, conversation_id)


@router.post(
    "/projects/{project_id}/conversations/{conversation_id}/summary",
    response_model=ConversationSummaryOut,
)
async def summarize_conversation(
    project_id: uuid.UUID,
    conversation_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
    provider: LLMProvider = Depends(get_provider),
):
    return await ConversationSummaryService(session, provider).summarize(project_id, conversation_id)
