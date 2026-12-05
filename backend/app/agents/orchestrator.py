"""AI Orchestrator: plan -> pick tools -> execute in dependency order -> persist state -> retry -> report.

Validation and automatic error-correction agents plug into `_attempt` / the retry loop in later phases;
today the orchestrator retries retryable failures and refuses to run tasks whose dependencies did not succeed.
"""
from __future__ import annotations

import asyncio
import logging
import uuid
from collections.abc import AsyncIterator
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.agents.planner import build_plan
from app.providers import LLMProvider
from app.repositories.project_repo import ProjectRepository
from app.repositories.task_repo import TaskRepository
from app.schemas.chat import ChatEvent
from app.schemas.execution import ToolResult
from app.schemas.understanding import RequestAnalysis
from app.tools import Tool, ToolContext, ToolError, ToolRegistry

log = logging.getLogger("ultron.orchestrator")


def _ev(name: str, **data: Any) -> ChatEvent:
    return ChatEvent(event=name, data=data)


class Orchestrator:
    def __init__(
        self,
        registry: ToolRegistry,
        factory: async_sessionmaker[AsyncSession],
        *,
        provider: LLMProvider | None = None,
        max_attempts: int = 2,
        task_timeout: float = 120.0,
        backoff_base: float = 0.5,
    ) -> None:
        self.registry = registry
        self.factory = factory
        self.provider = provider
        self.max_attempts = max(1, max_attempts)
        self.task_timeout = task_timeout
        self.backoff_base = backoff_base

    async def _attempt(self, tool: Tool, ctx: ToolContext) -> ToolResult:
        try:
            return await asyncio.wait_for(tool.run(ctx), timeout=self.task_timeout)
        except asyncio.TimeoutError:
            return ToolResult.fail("TOOL_TIMEOUT", "The task took too long to complete.", retryable=True)
        except ToolError as exc:
            return ToolResult.fail(exc.code, exc.message, retryable=exc.retryable)
        except Exception:
            log.exception("Tool %s crashed", tool.name)
            return ToolResult.fail("TOOL_CRASHED", "The tool failed unexpectedly.")

    async def execute(
        self,
        analysis: RequestAnalysis,
        *,
        project_id: uuid.UUID,
        conversation_id: uuid.UUID,
        project_state: dict[str, Any] | None = None,
    ) -> AsyncIterator[ChatEvent]:
        """Run every task in the analysis. Raises PlanError (before any work) if the plan is invalid."""
        plan = build_plan(analysis, self.registry)
        run_id = uuid.uuid4()
        async with self.factory() as s:
            db_ids = await TaskRepository(s).create_many(project_id, run_id, plan.steps)

        yield _ev("plan", run_id=str(run_id), steps=[
            {"id": st.task.id, "kind": st.task.kind, "title": st.task.title, "tool": st.tool,
             "depends_on": st.task.depends_on, "status": "pending"} for st in plan.steps
        ])

        statuses: dict[str, str] = {}
        results: dict[str, ToolResult] = {}
        report: list[dict[str, Any]] = []

        for st in plan.steps:
            task = st.task
            task_db_id = db_ids[task.id]
            blocked = [d for d in task.depends_on if statuses.get(d) != "succeeded"]
            if blocked:
                message = f"Skipped because required task(s) {', '.join(blocked)} did not succeed."
                result = ToolResult(status="failed", error_code="DEPENDENCY_NOT_MET", message=message)
                statuses[task.id] = "skipped"
                async with self.factory() as s:
                    await TaskRepository(s).set_status(task_db_id, "skipped", result.model_dump())
                report.append({"id": task.id, "kind": task.kind, "title": task.title, "status": "skipped",
                               "message": message, "error_code": "DEPENDENCY_NOT_MET"})
                yield _ev("task_finished", id=task.id, status="skipped", attempts=0, summary="", message=message,
                          error_code="DEPENDENCY_NOT_MET", retryable=False)
                continue

            tool = self.registry.get(st.tool)
            async with self.factory() as s:
                repo = TaskRepository(s)
                await repo.set_status(task_db_id, "running")
                execution_id = await repo.start_execution(task_db_id, tool.name)
            yield _ev("task_started", id=task.id, tool=tool.name)

            attempt = 0
            while True:
                attempt += 1
                ctx = ToolContext(
                    project_id=project_id, conversation_id=conversation_id, task=task,
                    dependencies={d: results[d] for d in task.depends_on},
                    project_state=project_state or {}, provider=self.provider, attempt=attempt,
                )
                result = await self._attempt(tool, ctx)
                if result.status != "failed" or not result.retryable or attempt >= self.max_attempts:
                    break
                yield _ev("task_retrying", id=task.id, attempt=attempt, message=result.message)
                await asyncio.sleep(self.backoff_base * (2 ** (attempt - 1)))

            statuses[task.id] = result.status
            results[task.id] = result
            async with self.factory() as s:
                repo = TaskRepository(s)
                await repo.finish_execution(execution_id, result.status, attempt, result.message if result.status != "succeeded" else None)
                await repo.set_status(task_db_id, result.status, result.model_dump())
                if result.status == "succeeded" and result.state_patch:
                    project = await ProjectRepository(s).get(project_id)
                    if project is not None:
                        await ProjectRepository(s).update_state(project, result.state_patch)
                        project_state = {**(project_state or {}), **result.state_patch}
            report.append({"id": task.id, "kind": task.kind, "title": task.title, "status": result.status,
                           "message": result.message or result.summary, "error_code": result.error_code})
            yield _ev("task_finished", id=task.id, status=result.status, attempts=attempt, summary=result.summary,
                      message=result.message, error_code=result.error_code, retryable=result.retryable)

        counts = {k: sum(1 for r in report if r["status"] == k) for k in ("succeeded", "failed", "unavailable", "skipped")}
        yield _ev("run_completed", run_id=str(run_id), total=len(report), tasks=report, **counts)
