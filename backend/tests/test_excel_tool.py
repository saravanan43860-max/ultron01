import uuid

import httpx
import openpyxl
import pytest

from app.repositories.excel_repo import ExcelRepository
from app.repositories.project_repo import ProjectRepository
from app.schemas.understanding import PlannedTask
from app.services.workspace import WorkspaceManager
from app.tools.base import ToolContext
from app.tools.excel_tool import ExcelTool
from tests.helpers import make_claude, tool_use

SPEC = {
    "title": "Sales Report", "description": "",
    "sheets": [{"name": "Sales", "headers": ["Month", "Amount"], "rows": [["Jan", "100"], ["Feb", "200"], ["Total", "=SUM(B2:B3)"]],
                "column_widths": {}, "number_formats": {}, "freeze_panes": None, "auto_filter": False, "bold_header": True,
                "merged_ranges": [], "table": None, "charts": []}],
    "output_filename": None,
}


def handler_for(payload, name):
    return lambda req: tool_use(payload, name=name)


@pytest.fixture
def workspaces(tmp_path):
    return WorkspaceManager(tmp_path, max_files=20, max_file_size=5_000_000)


@pytest.fixture
async def project(db_factory):
    async with db_factory() as s:
        return (await ProjectRepository(s).create("Shop Co", "spreadsheet")).id


def make_tool(workspaces, db_factory, **over):
    limits = dict(max_file_size=5_000_000, max_sheets=20, max_rows=5000, max_columns=50, max_cells=100_000)
    limits.update(over)
    return ExcelTool(workspaces, db_factory, **limits)


def ctx(project_id, task, provider, project_state=None):
    return ToolContext(project_id=project_id, conversation_id=uuid.uuid4(), task=task, provider=provider, project_state=project_state or {})


async def created(tool, project):
    task = PlannedTask(id="t1", kind="xlsx", title="Sales report")
    return await tool.run(ctx(project, task, make_claude(handler_for(SPEC, "submit_excel_specification"))))


async def test_create_succeeds_and_returns_state_patch(db_factory, workspaces, project):
    result = await created(make_tool(workspaces, db_factory), project)
    assert result.status == "succeeded"
    assert result.data["filename"] == "sales-report.xlsx" and result.data["sheet_names"] == ["Sales"]
    assert set(result.state_patch["excel"]) == {"workbook_id", "workspace_id"}

    async with db_factory() as s:
        books = await ExcelRepository(s).list_for_project(project)
        assert len(books) == 1 and books[0].status == "ready" and books[0].version == 1 and books[0].sheet_names == ["Sales"]


async def test_create_writes_a_real_workbook_with_the_formula(db_factory, workspaces, project):
    result = await created(make_tool(workspaces, db_factory), project)
    ws = workspaces.open(project, result.data["workspace_id"], category="excel")
    wb = openpyxl.load_workbook(ws.resolve(result.data["filename"]))
    assert wb["Sales"]["B4"].value == "=SUM(B2:B3)"


async def test_missing_provider_fails_without_crashing(db_factory, workspaces, project):
    tool = make_tool(workspaces, db_factory)
    result = await tool.run(ctx(project, PlannedTask(id="t1", kind="xlsx", title="x"), None))
    assert result.status == "failed" and result.error_code == "PROVIDER_NOT_CONFIGURED"


async def test_unusable_model_response_becomes_a_retryable_spec_failure(db_factory, workspaces, project):
    tool = make_tool(workspaces, db_factory)
    provider = make_claude(lambda r: httpx.Response(401, json={"error": {}}))
    result = await tool.run(ctx(project, PlannedTask(id="t1", kind="xlsx", title="x"), provider))
    assert result.status == "failed" and result.error_code == "SPEC_FAILED" and result.retryable is True


async def test_workbook_over_the_configured_limit_fails_cleanly_and_persists_nothing(db_factory, workspaces, project):
    tool = make_tool(workspaces, db_factory, max_rows=1)
    result = await created(tool, project)
    assert result.status == "failed" and result.error_code == "GENERATION_FAILED" and "row" in result.message
    async with db_factory() as s:
        assert await ExcelRepository(s).list_for_project(project) == []


async def test_edit_updates_same_workbook_bumps_version_and_syncs_title(db_factory, workspaces, project):
    tool = make_tool(workspaces, db_factory)
    state = (await created(tool, project)).state_patch

    updated = {**SPEC, "title": "Revenue Report", "sheets": [{**SPEC["sheets"][0], "name": "Revenue"}]}
    task = PlannedTask(id="t2", kind="xlsx", title="Rename the Sales sheet to Revenue", parameters={"action": "modify"})
    edited = await tool.run(ctx(project, task, make_claude(handler_for({"summary": "s", "specification": updated}, "submit_excel_edit")),
                                 project_state=state))
    assert edited.status == "succeeded" and edited.data["version"] == 2 and edited.data["sheet_names"] == ["Revenue"]

    async with db_factory() as s:
        books = await ExcelRepository(s).list_for_project(project)
        assert len(books) == 1  # edited in place, not a second workbook
        assert books[0].version == 2 and books[0].title == "Revenue Report" and books[0].sheet_names == ["Revenue"]

    ws = workspaces.open(project, state["excel"]["workspace_id"], category="excel")
    assert openpyxl.load_workbook(ws.resolve(edited.data["filename"])).sheetnames == ["Revenue"]


async def test_multiple_edits_increment_version_each_time(db_factory, workspaces, project):
    tool = make_tool(workspaces, db_factory)
    state = (await created(tool, project)).state_patch
    for expected_version in (2, 3, 4):
        task = PlannedTask(id="t", kind="xlsx", title="tweak", parameters={"action": "modify"})
        result = await tool.run(ctx(project, task, make_claude(handler_for({"summary": "s", "specification": SPEC}, "submit_excel_edit")),
                                     project_state=state))
        assert result.status == "succeeded" and result.data["version"] == expected_version


async def test_without_action_modify_an_existing_workbook_is_not_edited(db_factory, workspaces, project):
    tool = make_tool(workspaces, db_factory)
    state = (await created(tool, project)).state_patch
    task = PlannedTask(id="t2", kind="xlsx", title="A brand new inventory sheet")
    result = await tool.run(ctx(project, task, make_claude(handler_for({**SPEC, "title": "Inventory"}, "submit_excel_specification")),
                                 project_state=state))
    assert result.status == "succeeded" and result.data["workbook_id"] != state["excel"]["workbook_id"]
    async with db_factory() as s:
        assert len(await ExcelRepository(s).list_for_project(project)) == 2


async def test_edit_on_nonexistent_workbook_returns_workbook_not_found(db_factory, workspaces, project):
    tool = make_tool(workspaces, db_factory)
    stale = {"excel": {"workbook_id": str(uuid.uuid4()), "workspace_id": "a" * 32}}
    task = PlannedTask(id="t1", kind="xlsx", title="edit", parameters={"action": "modify"})
    result = await tool.run(ctx(project, task, make_claude(lambda r: httpx.Response(200)), project_state=stale))
    assert result.status == "failed" and result.error_code == "WORKBOOK_NOT_FOUND"


async def test_failed_edit_leaves_the_stored_workbook_untouched(db_factory, workspaces, project):
    tool = make_tool(workspaces, db_factory)
    state = (await created(tool, project)).state_patch
    task = PlannedTask(id="t2", kind="xlsx", title="edit", parameters={"action": "modify"})
    result = await tool.run(ctx(project, task, make_claude(lambda r: httpx.Response(401, json={"error": {}})), project_state=state))
    assert result.status == "failed" and result.error_code == "EDIT_FAILED"
    async with db_factory() as s:
        book = (await ExcelRepository(s).list_for_project(project))[0]
        assert book.version == 1 and book.title == "Sales Report"


async def test_edit_that_changes_the_title_keeps_one_stable_file(db_factory, workspaces, project):
    tool = make_tool(workspaces, db_factory)
    first = await created(tool, project)
    state = first.state_patch
    original_name = first.data["filename"]

    retitled = {**SPEC, "title": "Zeta Completely Different Title"}
    task = PlannedTask(id="t2", kind="xlsx", title="Change the title", parameters={"action": "modify"})
    edited = await tool.run(ctx(project, task, make_claude(handler_for({"summary": "s", "specification": retitled}, "submit_excel_edit")),
                                 project_state=state))
    assert edited.status == "succeeded"
    assert edited.data["filename"] == original_name  # not "zeta-completely-different-title.xlsx"

    ws = workspaces.open(project, state["excel"]["workspace_id"], category="excel")
    assert [f for f in ws.list_files() if f.endswith(".xlsx")] == [original_name]  # no orphaned stale copy
