import pytest

from app.agents.planner import PlanError, build_plan
from app.schemas.understanding import PlannedTask, RequestAnalysis
from app.tools import ToolRegistry, default_registry


def T(id_, kind="pdf", deps=()):
    return PlannedTask(id=id_, kind=kind, title=id_, depends_on=list(deps))


def analysis(*tasks):
    # model_construct skips validators so the planner's own defences can be tested
    return RequestAnalysis.model_construct(intent="create", summary="s", tasks=list(tasks), needs_clarification=False)


def test_independent_tasks_keep_original_order_and_map_to_tools():
    plan = build_plan(analysis(T("t1", "website"), T("t2", "xlsx"), T("t3", "logo")), default_registry())
    assert [(s.order, s.task.id, s.tool) for s in plan.steps] == [
        (1, "t1", "generate_website"), (2, "t2", "generate_xlsx"), (3, "t3", "generate_image"),
    ]


def test_dependencies_run_first():
    plan = build_plan(analysis(T("t1", "pptx", ["t2"]), T("t2", "website"), T("t3", "pdf")), default_registry())
    assert [s.task.id for s in plan.steps] == ["t2", "t1", "t3"]


def test_cycle_is_rejected():
    with pytest.raises(PlanError, match="cycle"):
        build_plan(analysis(T("t1", deps=["t2"]), T("t2", deps=["t1"])), default_registry())


def test_unknown_dependency_is_rejected():
    with pytest.raises(PlanError, match="unknown"):
        build_plan(analysis(T("t1", deps=["t9"])), default_registry())


def test_missing_tool_is_rejected():
    with pytest.raises(PlanError, match="No tool"):
        build_plan(analysis(T("t1", "pdf")), ToolRegistry())
