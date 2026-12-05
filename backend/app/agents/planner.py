"""Turns a RequestAnalysis into an ordered ExecutionPlan (dependencies first, otherwise original order)."""
from app.schemas.execution import ExecutionPlan, PlanStep
from app.schemas.understanding import PlannedTask, RequestAnalysis
from app.tools import ToolRegistry, UnknownToolError


class PlanError(Exception):
    code = "PLAN_INVALID"


def build_plan(analysis: RequestAnalysis, registry: ToolRegistry) -> ExecutionPlan:
    ids = {t.id for t in analysis.tasks}
    for t in analysis.tasks:
        missing = [d for d in t.depends_on if d not in ids]
        if missing:
            raise PlanError(f"Task {t.id} depends on unknown task(s): {', '.join(missing)}.")

    remaining: list[PlannedTask] = list(analysis.tasks)
    done: set[str] = set()
    ordered: list[PlannedTask] = []
    while remaining:
        nxt = next((t for t in remaining if all(d in done for d in t.depends_on)), None)
        if nxt is None:
            raise PlanError("Task dependencies contain a cycle.")
        ordered.append(nxt)
        done.add(nxt.id)
        remaining.remove(nxt)

    steps: list[PlanStep] = []
    for i, task in enumerate(ordered, start=1):
        try:
            tool = registry.for_kind(task.kind)
        except UnknownToolError:
            raise PlanError(f"No tool is registered for task kind '{task.kind}'.") from None
        steps.append(PlanStep(order=i, task=task, tool=tool.name))
    return ExecutionPlan(steps=steps)
