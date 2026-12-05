import uuid
from typing import get_args

import pytest

from app.schemas.execution import ToolResult
from app.schemas.understanding import PlannedTask, TaskKind
from app.tools import Tool, ToolContext, ToolRegistry, UnknownToolError, default_registry


def ctx(kind: str = "pdf") -> ToolContext:
    return ToolContext(
        project_id=uuid.uuid4(), conversation_id=uuid.uuid4(), task=PlannedTask(id="t1", kind=kind, title="Notes", requirements=["20 pages"])
    )


@pytest.mark.parametrize("kind", get_args(TaskKind))
async def test_every_task_kind_has_a_tool_that_is_honest(kind):
    tool = default_registry().for_kind(kind)
    result = await tool.run(ctx(kind))
    assert result.status == "unavailable" and result.error_code == "TOOL_NOT_AVAILABLE" and not result.retryable
    assert "Nothing was created" in (result.message or "") and not result.artifacts


def test_specs_expose_structured_schemas():
    specs = {s["name"]: s for s in default_registry().specs()}
    assert set(specs) == {
        "generate_website", "generate_code", "generate_pdf", "generate_docx", "generate_xlsx",
        "generate_pptx", "analyze_image", "generate_image", "edit_image", "search_information",
    }
    for spec in specs.values():
        assert {"title", "requirements", "parameters"} <= set(spec["input_schema"]["properties"])
        assert spec["available"] is False and spec["task_kinds"]
    assert specs["generate_image"]["task_kinds"] == ["image_generate", "logo"]


def test_unknown_kind_raises():
    with pytest.raises(UnknownToolError):
        ToolRegistry().for_kind("pdf")


async def test_registering_a_real_tool_replaces_the_placeholder():
    class RealPdf(Tool):
        name, description, kinds = "generate_pdf", "Real PDF", ("pdf",)

        async def run(self, c):
            return ToolResult.ok("made it")

    registry = default_registry()
    registry.register(RealPdf())
    assert registry.for_kind("pdf").available is True
    assert (await registry.for_kind("pdf").run(ctx())).status == "succeeded"
    assert registry.for_kind("docx").available is False  # others untouched
