import uuid
import zipfile
from io import BytesIO

import openpyxl
import pytest

from app.api.deps import get_provider, get_workspace_manager
from app.main import app
from app.services.workspace import WorkspaceManager
from tests.helpers import make_claude, tool_use

SPEC = {
    "title": "Sales Report", "description": "",
    "sheets": [{"name": "Sales", "headers": ["Month", "Amount"], "rows": [["Jan", "100"], ["Feb", "200"], ["Total", "=SUM(B2:B3)"]],
                "column_widths": {}, "number_formats": {}, "freeze_panes": None, "auto_filter": False, "bold_header": True,
                "merged_ranges": [], "table": None, "charts": []}],
    "output_filename": None,
}


@pytest.fixture(autouse=True)
def workspace_root(tmp_path):
    app.dependency_overrides[get_workspace_manager] = lambda: WorkspaceManager(tmp_path, max_files=20, max_file_size=5_000_000)
    yield
    app.dependency_overrides.pop(get_workspace_manager, None)


async def new_project(client) -> str:
    return (await client.post("/api/projects", json={"name": "Shop Co"})).json()["id"]


@pytest.fixture
async def workbook(client, db_factory, tmp_path):
    from app.repositories.project_repo import ProjectRepository
    from app.schemas.understanding import PlannedTask
    from app.tools.base import ToolContext
    from app.tools.excel_tool import ExcelTool

    workspaces = WorkspaceManager(tmp_path, max_files=20, max_file_size=5_000_000)
    async with db_factory() as s:
        project = await ProjectRepository(s).create("Shop Co", "spreadsheet")
    tool = ExcelTool(workspaces, db_factory, max_file_size=5_000_000, max_sheets=20, max_rows=5000, max_columns=50, max_cells=100_000)
    task = PlannedTask(id="t1", kind="xlsx", title="Sales report")
    result = await tool.run(ToolContext(project_id=project.id, conversation_id=uuid.uuid4(), task=task,
                                         provider=make_claude(lambda r: tool_use(SPEC, name="submit_excel_specification"))))
    assert result.status == "succeeded", result.message
    return {"project_id": str(project.id), "excel_id": result.data["workbook_id"]}


async def test_list_and_get_workbook(client, workbook):
    listed = (await client.get(f"/api/projects/{workbook['project_id']}/excels")).json()
    assert len(listed) == 1 and listed[0]["sheet_names"] == ["Sales"] and listed[0]["files"] == ["sales-report.xlsx"]

    got = (await client.get(f"/api/projects/{workbook['project_id']}/excels/{workbook['excel_id']}")).json()
    assert got["status"] == "ready" and got["title"] == "Sales Report" and got["version"] == 1


async def test_get_workbook_404_for_wrong_project(client, workbook):
    other = await new_project(client)
    assert (await client.get(f"/api/projects/{other}/excels/{workbook['excel_id']}")).status_code == 404


async def test_get_workbook_404_for_unknown_workbook(client, workbook):
    assert (await client.get(f"/api/projects/{workbook['project_id']}/excels/{uuid.uuid4()}")).status_code == 404


async def test_excels_endpoint_404_for_unknown_project(client):
    assert (await client.get(f"/api/projects/{uuid.uuid4()}/excels")).status_code == 404


async def test_validate_endpoint_reports_a_healthy_workbook(client, workbook):
    result = (await client.post(f"/api/projects/{workbook['project_id']}/excels/{workbook['excel_id']}/validate")).json()
    assert result == {"valid": True, "issues": []}


async def test_validate_endpoint_detects_a_corrupted_file(client, workbook, tmp_path):
    for path in tmp_path.rglob("*.xlsx"):
        path.write_bytes(b"corrupted")
    result = (await client.post(f"/api/projects/{workbook['project_id']}/excels/{workbook['excel_id']}/validate")).json()
    assert result["valid"] is False and "could not be opened" in result["issues"][0]["problem"]


async def test_edit_endpoint_updates_workbook_title_version_and_file(client, workbook):
    updated = {**SPEC, "title": "Revenue Report", "sheets": [{**SPEC["sheets"][0], "name": "Revenue"}]}
    app.dependency_overrides[get_provider] = lambda: make_claude(
        lambda r: tool_use({"summary": "s", "specification": updated}, name="submit_excel_edit"))
    r = await client.post(f"/api/projects/{workbook['project_id']}/excels/{workbook['excel_id']}/edit",
                           json={"instruction": "Rename the Sales sheet to Revenue"})
    body = r.json()
    assert r.status_code == 200 and body["title"] == "Revenue Report" and body["version"] == 2
    assert body["sheet_names"] == ["Revenue"] and body["files"] == ["sales-report.xlsx"]


async def test_edit_endpoint_surfaces_provider_failure_without_touching_the_workbook(client, workbook):
    import httpx

    app.dependency_overrides[get_provider] = lambda: make_claude(lambda r: httpx.Response(401, json={"error": {}}))
    r = await client.post(f"/api/projects/{workbook['project_id']}/excels/{workbook['excel_id']}/edit", json={"instruction": "x"})
    assert r.status_code == 400 and r.json()["success"] is False
    got = (await client.get(f"/api/projects/{workbook['project_id']}/excels/{workbook['excel_id']}")).json()
    assert got["version"] == 1 and got["title"] == "Sales Report"


async def test_edit_endpoint_rejects_an_empty_instruction(client, workbook):
    # get_provider is overridden so the outcome doesn't depend on FastAPI's dependency-vs-body validation order.
    app.dependency_overrides[get_provider] = lambda: make_claude(lambda r: tool_use(SPEC, name="submit_excel_edit"))
    r = await client.post(f"/api/projects/{workbook['project_id']}/excels/{workbook['excel_id']}/edit", json={"instruction": ""})
    assert r.status_code == 422


async def test_export_downloads_the_real_workbook_bytes(client, workbook):
    r = await client.get(f"/api/projects/{workbook['project_id']}/excels/{workbook['excel_id']}/export")
    assert r.status_code == 200
    assert r.headers["content-type"] == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    assert zipfile.is_zipfile(BytesIO(r.content))
    assert openpyxl.load_workbook(BytesIO(r.content))["Sales"]["B4"].value == "=SUM(B2:B3)"


async def test_export_does_not_expose_filesystem_paths(client, workbook, tmp_path):
    r = await client.get(f"/api/projects/{workbook['project_id']}/excels/{workbook['excel_id']}")
    assert str(tmp_path) not in r.text and "storage" not in r.text.lower()
    exported = await client.get(f"/api/projects/{workbook['project_id']}/excels/{workbook['excel_id']}/export")
    assert str(tmp_path) not in str(exported.headers)
