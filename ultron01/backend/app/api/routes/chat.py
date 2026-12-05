import uuid

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_chat_service
from app.core.errors import NotFoundError
from app.db.session import get_session
from app.repositories.chat_repo import ConversationRepository, MessageRepository
from app.repositories.project_repo import ProjectRepository
from app.schemas.chat import ChatRequest, ChatResponse, ConversationOut, MessageOut
from app.services.chat_service import ChatService

router = APIRouter(tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
async def chat(body: ChatRequest, service: ChatService = Depends(get_chat_service)):
    ctx = await service.prepare(body.project_id, body.conversation_id, body.message)
    return await service.run(ctx)


@router.post("/chat/stream")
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
async def list_messages(conversation_id: uuid.UUID, session: AsyncSession = Depends(get_session)):
    if await ConversationRepository(session).get(conversation_id) is None:
        raise NotFoundError("Conversation not found.")
    return await MessageRepository(session).list(conversation_id)
