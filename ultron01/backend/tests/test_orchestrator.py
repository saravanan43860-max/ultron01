import asyncio
import uuid

import pytest

from app.agents.orchestrator import Orchestrator
from app.agents.planner import PlanError
from app.repositories.project_repo import ProjectRepository
from app.repositories.task_repo import TaskRepository
from app.schemas.execution import ToolResult
from app.schemas.understanding import PlannedTask, RequestAnalysis
from app.tools import Tool, ToolError, ToolRegistry, default_registry


class Scripted(Tool):
    """Test double for the Tool interface: replays a script of results/exceptions and records every call."""

    def __init__(self, name, kinds, script):
        self.name, self.description, self.kinds = name, "scripted", kinds
        self.script, self.calls = script, []

    async def run(self, ctx):
        self.calls.append(ctx)
        action = self.script[min(len(self.calls) - 1, len(self.script) - 1)]
        if action == "hang":
            await asyncio.sleep(5)
        if isinstance(action, Exception):
            raise action
        return action


def T(id_, kind, deps=()):
    return PlannedTask(id=id_, kind=kind, title=f"task {id_}", depends_on=list(deps))


def analysis(*tasks):
    return RequestAnalysis(intent="create", summary="s", tasks=list(tasks))


def registry(*tools):
    reg = ToolRegistry()
    for t in tools:
        reg.register(t)
    return reg


@pytest.fixture
async def project_id(db_factory):
    async with db_factory() as s:
        return (await ProjectRepository(s).create("P", "general")).id


async def run(reg, db_factory, pid, an, **kw):
    orch = Orchestrator(reg, db_factory, max_attempts=kw.pop("max_attempts", 2), task_timeout=kw.pop("task_timeout", 1.0), backoff_base=0)
    return [e async for e in orch.execute(an, project_id=pid, conversation_id=uuid.uuid4())]


async def stored(db_factory, pid):
    async with db_factory() as s:
        repo = TaskRepository(s)
        tasks = await repo.list_for_project(pid)
        return tasks, {t.local_id: await repo.executions_for_task(t.id) for t in tasks}


def names(events):
    return [e.event for e in events]


def finished(events):
    return {e.data["id"]: e.data for e in events if e.event == "task_finished"}


async def test_success_chain_passes_dependency_results(db_factory, project_id):
    pdf = Scripted("generate_pdf", ("pdf",), [ToolResult.ok("pdf ready", {"pages": 3})])
    docx = Scripted("generate_docx", ("docx",), [ToolResult.ok("docx ready")])
    events = await run(registry(pdf, docx), db_factory, project_id, analysis(T("t1", "pdf"), T("t2", "docx", ["t1"])))
    assert names(events) == ["plan", "task_started", "task_finished", "task_started", "task_finished", "run_completed"]
    assert docx.calls[0].dependencies["t1"].data == {"pages": 3}
    assert events[-1].data["succeeded"] == 2 and events[-1].data["total"] == 2
    tasks, execs = await stored(db_factory, project_id)
    assert [t.status for t in tasks] == ["succeeded", "succeeded"]
    assert tasks[0].result["summary"] == "pdf ready" and tasks[0].params["tool"] == "generate_pdf"
    assert [e.attempts for e in execs["t1"]] == [1] and execs["t1"][0].status == "succeeded"


async def test_retryable_failure_is_retried_then_succeeds(db_factory, project_id):
    tool = Scripted("generate_pdf", ("pdf",), [ToolResult.fail("FLAKY", "try again", retryable=True), ToolResult.ok("ok")])
    events = await run(registry(tool), db_factory, project_id, analysis(T("t1", "pdf")))
    assert "task_retrying" in names(events) and len(tool.calls) == 2 and tool.calls[1].attempt == 2
    assert finished(events)["t1"]["status"] == "succeeded" and finished(events)["t1"]["attempts"] == 2
    _, execs = await stored(db_factory, project_id)
    assert execs["t1"][0].attempts == 2 and execs["t1"][0].error is None


async def test_tool_error_with_retryable_flag_is_retried(db_factory, project_id):
    tool = Scripted("generate_pdf", ("pdf",), [ToolError("X", "temporary", retryable=True), ToolResult.ok("ok")])
    events = await run(registry(tool), db_factory, project_id, analysis(T("t1", "pdf")))
    assert finished(events)["t1"]["status"] == "succeeded" and len(tool.calls) == 2


async def test_retries_are_limited_and_dependents_are_skipped(db_factory, project_id):
    bad = Scripted("generate_pdf", ("pdf",), [ToolResult.fail("FLAKY", "still broken", retryable=True)])
    dep = Scripted("generate_docx", ("docx",), [ToolResult.ok("never runs")])
    events = await run(registry(bad, dep), db_factory, project_id, analysis(T("t1", "pdf"), T("t2", "docx", ["t1"])))
    f = finished(events)
    assert len(bad.calls) == 2 and f["t1"]["status"] == "failed" and f["t1"]["attempts"] == 2
    assert f["t2"]["status"] == "skipped" and dep.calls == []
    assert events[-1].data["failed"] == 1 and events[-1].data["skipped"] == 1
    tasks, execs = await stored(db_factory, project_id)
    assert [t.status for t in tasks] == ["failed", "skipped"]
    assert execs["t1"][0].status == "failed" and execs["t1"][0].error == "still broken"


async def test_non_retryable_failure_is_not_retried(db_factory, project_id):
    tool = Scripted("generate_pdf", ("pdf",), [ToolResult.fail("BAD_INPUT", "nope")])
    events = await run(registry(tool), db_factory, project_id, analysis(T("t1", "pdf")))
    assert len(tool.calls) == 1 and "task_retrying" not in names(events)


async def test_crashing_tool_is_contained_and_not_retried(db_factory, project_id):
    tool = Scripted("generate_pdf", ("pdf",), [RuntimeError("boom")])
    events = await run(registry(tool), db_factory, project_id, analysis(T("t1", "pdf")))
    f = finished(events)["t1"]
    assert f["status"] == "failed" and f["error_code"] == "TOOL_CRASHED" and len(tool.calls) == 1
    assert "boom" not in str(events[-1].data)  # internal error text is not leaked


async def test_timeout_is_enforced_and_retried(db_factory, project_id):
    tool = Scripted("generate_pdf", ("pdf",), ["hang"])
    events = await run(registry(tool), db_factory, project_id, analysis(T("t1", "pdf")), task_timeout=0.05)
    f = finished(events)["t1"]
    assert f["status"] == "failed" and f["error_code"] == "TOOL_TIMEOUT" and f["attempts"] == 2


async def test_unavailable_placeholder_blocks_dependents_and_creates_nothing(db_factory, project_id):
    events = await run(default_registry(), db_factory, project_id, analysis(T("t1", "website"), T("t2", "pptx", ["t1"])))
    f = finished(events)
    assert f["t1"]["status"] == "unavailable" and f["t1"]["error_code"] == "TOOL_NOT_AVAILABLE"
    assert f["t2"]["status"] == "skipped"
    assert events[-1].data["unavailable"] == 1 and events[-1].data["skipped"] == 1 and events[-1].data["succeeded"] == 0
    tasks, _ = await stored(db_factory, project_id)
    assert [t.status for t in tasks] == ["unavailable", "skipped"]


async def test_invalid_plan_fails_before_anything_is_persisted(db_factory, project_id):
    cyc = RequestAnalysis.model_construct(
        intent="create", summary="s", tasks=[T("t1", "pdf", ["t2"]), T("t2", "pdf", ["t1"])],
        needs_clarification=False, clarification_question=None, project_type_hint=None,
    )
    with pytest.raises(PlanError):
        await run(default_registry(), db_factory, project_id, cyc)
    assert (await stored(db_factory, project_id))[0] == []
