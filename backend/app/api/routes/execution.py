import uuid
from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_tool_registry
from app.core.errors import NotFoundError
from app.db.session import get_session
from app.repositories.project_repo import ProjectRepository
from app.repositories.task_repo import TaskRepository
from app.schemas.execution import TaskOut
from app.tools import ToolRegistry

router = APIRouter(tags=["execution"])


@router.get("/tools")
async def list_tools(registry: ToolRegistry = Depends(get_tool_registry)) -> list[dict[str, Any]]:
    """Registered tools with their structured input schemas and whether each is actually available."""
    return registry.specs()


@router.get("/projects/{project_id}/tasks", response_model=list[TaskOut])
async def list_tasks(project_id: uuid.UUID, session: AsyncSession = Depends(get_session)):
    if await ProjectRepository(session).get(project_id) is None:
        raise NotFoundError("Project not found.")
    return await TaskRepository(session).list_for_project(project_id)
