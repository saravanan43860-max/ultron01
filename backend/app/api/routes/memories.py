from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_session
from app.core.config import get_settings
from app.schemas.memory import MemoryCreate, MemoryOut, MemoryUpdate
from app.services.memory_retrieval import MemoryRetrievalService
from app.services.memory_service import MemoryService

router = APIRouter(prefix="/projects/{project_id}/memories", tags=["memories"])


@router.get("", response_model=list[MemoryOut])
async def list_memories(
    project_id: uuid.UUID,
    conversation_id: uuid.UUID | None = None,
    session: AsyncSession = Depends(get_session),
):
    service = MemoryService(session)
    if conversation_id is not None:
        return await service.list_for_conversation(project_id, conversation_id)
    return await service.list_for_project(project_id)


@router.post("", response_model=MemoryOut, status_code=201)
async def create_memory(
    project_id: uuid.UUID, body: MemoryCreate, session: AsyncSession = Depends(get_session)
):
    return await MemoryService(session).create(project_id, body)


@router.get("/relevant", response_model=list[MemoryOut])
async def retrieve_relevant_memories(
    project_id: uuid.UUID,
    query: str = Query(min_length=1, max_length=20_000),
    conversation_id: uuid.UUID | None = None,
    limit: int | None = Query(default=None, ge=1, le=20),
    session: AsyncSession = Depends(get_session),
):
    service = MemoryRetrievalService(session, get_settings().memory_retrieval_limit)
    return await service.retrieve(project_id, conversation_id, query, limit)


@router.get("/{memory_id}", response_model=MemoryOut)
async def get_memory(
    project_id: uuid.UUID, memory_id: uuid.UUID, session: AsyncSession = Depends(get_session)
):
    return await MemoryService(session).get(project_id, memory_id)


@router.patch("/{memory_id}", response_model=MemoryOut)
async def update_memory(
    project_id: uuid.UUID,
    memory_id: uuid.UUID,
    body: MemoryUpdate,
    session: AsyncSession = Depends(get_session),
):
    return await MemoryService(session).update(project_id, memory_id, body)


@router.delete("/{memory_id}", status_code=204)
async def delete_memory(
    project_id: uuid.UUID, memory_id: uuid.UUID, session: AsyncSession = Depends(get_session)
):
    await MemoryService(session).delete(project_id, memory_id)
    return Response(status_code=204)
