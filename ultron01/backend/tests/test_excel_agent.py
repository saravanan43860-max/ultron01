import json
import uuid

import httpx
import pytest

from app.agents.excel_agent import ExcelAgent, ExcelAgentError
from app.schemas.excel import ExcelSpecification
from app.services.workspace import WorkspaceManager
from tests.helpers import make_claude, tool_use

EXCEL_SPEC = {
    "title": "Sales Report", "description": "",
    "sheets": [{"name": "Sales", "headers": ["Month", "Amount"], "rows": [["Jan", "100"], ["Total", "=SUM(B2:B2)"]],
                "column_widths": {}, "number_formats": {}, "freeze_panes": None, "auto_filter": False, "bold_header": True,
                "merged_ranges": [], "table": None, "charts": []}],
    "output_filename": None,
}


def ws(tmp_path):
    return WorkspaceManager(tmp_path, max_files=20, max_file_size=5_000_000).create(uuid.uuid4(), category="excel")


async def test_derive_specification_uses_forced_tool():
    def handler(req):
        body = json.loads(req.content)
        assert body["tool_choice"] == {"type": "tool", "name": "submit_excel_specification"}
        assert "Monthly expenses" in body["messages"][0]["content"]
        return tool_use(EXCEL_SPEC, name="submit_excel_specification")

    agent = ExcelAgent(make_claude(handler))
    spec = await agent.derive_specification(title="Monthly expenses", requirements=["with totals"], parameters={})
    assert spec.title == "Sales Report" and spec.sheets[0].rows[1][1] == "=SUM(B2:B2)"


async def test_derive_specification_rejects_an_invalid_model_response_after_repair_attempt():
    bad = {**EXCEL_SPEC, "sheets": []}
    agent = ExcelAgent(make_claude(lambda r: tool_use(bad, name="submit_excel_specification")))
    with pytest.raises(Exception) as exc_info:
        await agent.derive_specification(title="x", requirements=[], parameters={})
    assert getattr(exc_info.value, "code", "") == "STRUCTURED_OUTPUT_INVALID"


def test_generate_and_validate_succeeds(tmp_path):
    agent = ExcelAgent(make_claude(lambda r: httpx.Response(200)))
    filename, v = agent.generate_and_validate(ExcelSpecification.model_validate(EXCEL_SPEC), ws(tmp_path))
    assert filename.endswith(".xlsx") and v.valid


def test_generate_and_validate_raises_on_limit_violation(tmp_path):
    agent = ExcelAgent(make_claude(lambda r: httpx.Response(200)), max_rows=1)
    with pytest.raises(ExcelAgentError) as exc_info:
        agent.generate_and_validate(ExcelSpecification.model_validate(EXCEL_SPEC), ws(tmp_path))
    assert exc_info.value.code == "GENERATION_FAILED" and "row" in exc_info.value.message


def test_generate_and_validate_raises_on_generation_failure(tmp_path, monkeypatch):
    from app.schemas.excel import GenerationResult

    monkeypatch.setattr("app.agents.excel_agent.generate_xlsx", lambda *a, **k: GenerationResult(
        success=False, workspace_id="x", message="disk full"))
    agent = ExcelAgent(make_claude(lambda r: httpx.Response(200)))
    with pytest.raises(ExcelAgentError, match="disk full"):
        agent.generate_and_validate(ExcelSpecification.model_validate(EXCEL_SPEC), ws(tmp_path))


async def test_edit_uses_forced_tool_and_returns_new_specification():
    updated = {**EXCEL_SPEC, "sheets": [{**EXCEL_SPEC["sheets"][0], "name": "Revenue"}]}

    def handler(req):
        body = json.loads(req.content)
        assert body["tool_choice"] == {"type": "tool", "name": "submit_excel_edit"}
        assert "Rename the Sales sheet" in body["messages"][0]["content"]
        assert '"name":"Sales"' in body["messages"][0]["content"]  # the current spec is sent as context
        return tool_use({"summary": "renamed", "specification": updated}, name="submit_excel_edit")

    agent = ExcelAgent(make_claude(handler))
    new_spec = await agent.edit("Rename the Sales sheet to Revenue", ExcelSpecification.model_validate(EXCEL_SPEC))
    assert new_spec.sheets[0].name == "Revenue"


async def test_edit_wraps_provider_failure():
    agent = ExcelAgent(make_claude(lambda r: httpx.Response(401, json={"error": {}})))
    with pytest.raises(ExcelAgentError) as exc_info:
        await agent.edit("do something", ExcelSpecification.model_validate(EXCEL_SPEC))
    assert exc_info.value.code == "EDIT_FAILED"
