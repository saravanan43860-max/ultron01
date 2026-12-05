import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AgentExecution, Task
from app.schemas.execution import PlanStep


class TaskRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create_many(self, project_id: uuid.UUID, run_id: uuid.UUID, steps: list[PlanStep]) -> dict[str, uuid.UUID]:
        """Persist one pending Task per plan step. Returns planner id (t1...) -> database id."""
        tasks: dict[str, Task] = {}
        for step in steps:
            t = step.task
            task = Task(
                project_id=project_id, run_id=run_id, local_id=t.id, kind=t.kind, status="pending",
                params={"title": t.title, "requirements": t.requirements, "parameters": t.parameters,
                        "depends_on": t.depends_on, "tool": step.tool, "order": step.order},
            )
            self.session.add(task)
            tasks[t.id] = task
        await self.session.commit()
        return {local: task.id for local, task in tasks.items()}

    async def set_status(self, task_id: uuid.UUID, status: str, result: dict[str, Any] | None = None) -> None:
        task = await self.session.get(Task, task_id)
        assert task is not None
        task.status = status
        if result is not None:
            task.result = result
        await self.session.commit()

    async def start_execution(self, task_id: uuid.UUID, agent: str) -> uuid.UUID:
        ex = AgentExecution(task_id=task_id, agent=agent, status="running", attempts=0)
        self.session.add(ex)
        await self.session.commit()
        return ex.id

    async def finish_execution(self, execution_id: uuid.UUID, status: str, attempts: int, error: str | None) -> None:
        ex = await self.session.get(AgentExecution, execution_id)
        assert ex is not None
        ex.status, ex.attempts, ex.error = status, attempts, error
        await self.session.commit()

    async def list_for_project(self, project_id: uuid.UUID) -> list[Task]:
        rows = (await self.session.execute(select(Task).where(Task.project_id == project_id))).scalars()
        return sorted(rows, key=lambda t: (t.created_at, (t.params or {}).get("order", 0)))

    async def executions_for_task(self, task_id: uuid.UUID) -> list[AgentExecution]:
        rows = await self.session.execute(select(AgentExecution).where(AgentExecution.task_id == task_id))
        return list(rows.scalars())
