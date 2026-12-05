import uuid
from io import BytesIO

import pytest
from pptx import Presentation as PptxDocument

from app.api.deps import get_provider, get_workspace_manager
from app.main import app
from app.services.workspace import WorkspaceManager
from tests.helpers import make_claude, tool_use

SPEC = {
    "title": "AI Overview", "subtitle": None, "author": None, "theme": "professional", "language": "en",
    "slides": [
        {"layout": "title", "title": "AI Overview", "subtitle": None, "body": [], "notes": None, "table": None,
         "chart": None, "diagram_steps": [], "left_column": [], "right_column": [], "quote": None,
         "quote_author": None, "image_path": None},
        {"layout": "title_content", "title": "Points", "subtitle": None, "body": ["one", "two"], "notes": None,
         "table": None, "chart": None, "diagram_steps": [], "left_column": [], "right_column": [], "quote": None,
         "quote_author": None, "image_path": None},
    ],
    "output_filename": None,
}


@pytest.fixture(autouse=True)
def workspace_root(tmp_path):
    app.dependency_overrides[get_workspace_manager] = lambda: WorkspaceManager(tmp_path, max_files=20, max_file_size=20_000_000)
    yield
    app.dependency_overrides.pop(get_workspace_manager, None)


async def new_project(client) -> str:
    return (await client.post("/api/projects", json={"name": "College Co"})).json()["id"]


@pytest.fixture
async def presentation(client, db_factory, tmp_path):
    from app.repositories.project_repo import ProjectRepository
    from app.schemas.understanding import PlannedTask
    from app.tools.base import ToolContext
    from app.tools.pptx_tool import PptxTool

    workspaces = WorkspaceManager(tmp_path, max_files=20, max_file_size=20_000_000)
    async with db_factory() as s:
        project = await ProjectRepository(s).create("College Co", "presentation")
    tool = PptxTool(workspaces, db_factory, max_file_size=20_000_000, max_slides=100)
    task = PlannedTask(id="t1", kind="pptx", title="AI overview deck")
    result = await tool.run(ToolContext(project_id=project.id, conversation_id=uuid.uuid4(), task=task,
                                         provider=make_claude(lambda r: tool_use(SPEC, name="submit_pptx_specification"))))
    assert result.status == "succeeded", result.message
    return {"project_id": str(project.id), "ppt_id": result.data["presentation_id"]}


async def test_list_and_get_presentation(client, presentation):
    listed = (await client.get(f"/api/projects/{presentation['project_id']}/ppts")).json()
    assert len(listed) == 1 and listed[0]["slide_count"] == 2 and listed[0]["files"] == ["ai-overview.pptx"]

    got = (await client.get(f"/api/projects/{presentation['project_id']}/ppts/{presentation['ppt_id']}")).json()
    assert got["status"] == "ready" and got["title"] == "AI Overview" and got["version"] == 1


async def test_get_presentation_404_for_wrong_project(client, presentation):
    other = await new_project(client)
    assert (await client.get(f"/api/projects/{other}/ppts/{presentation['ppt_id']}")).status_code == 404


async def test_get_presentation_404_for_unknown_presentation(client, presentation):
    assert (await client.get(f"/api/projects/{presentation['project_id']}/ppts/{uuid.uuid4()}")).status_code == 404


async def test_ppts_endpoint_404_for_unknown_project(client):
    assert (await client.get(f"/api/projects/{uuid.uuid4()}/ppts")).status_code == 404


async def test_validate_endpoint_reports_a_healthy_presentation(client, presentation):
    result = (await client.post(f"/api/projects/{presentation['project_id']}/ppts/{presentation['ppt_id']}/validate")).json()
    assert result == {"valid": True, "issues": []}


async def test_validate_endpoint_detects_a_corrupted_file(client, presentation, tmp_path):
    for path in tmp_path.rglob("*.pptx"):
        path.write_bytes(b"corrupted")
    result = (await client.post(f"/api/projects/{presentation['project_id']}/ppts/{presentation['ppt_id']}/validate")).json()
    assert result["valid"] is False and "could not be opened" in result["issues"][0]["problem"]


async def test_edit_endpoint_updates_title_version_and_file(client, presentation):
    updated = {**SPEC, "title": "AI Deep Dive"}
    app.dependency_overrides[get_provider] = lambda: make_claude(
        lambda r: tool_use({"summary": "s", "specification": updated}, name="submit_pptx_edit"))
    r = await client.post(f"/api/projects/{presentation['project_id']}/ppts/{presentation['ppt_id']}/edit",
                           json={"instruction": "Change the title"})
    body = r.json()
    assert r.status_code == 200 and body["title"] == "AI Deep Dive" and body["version"] == 2
    assert body["files"] == ["ai-overview.pptx"]  # stable filename across the edit


async def test_edit_endpoint_surfaces_provider_failure_without_touching_the_presentation(client, presentation):
    import httpx

    app.dependency_overrides[get_provider] = lambda: make_claude(lambda r: httpx.Response(401, json={"error": {}}))
    r = await client.post(f"/api/projects/{presentation['project_id']}/ppts/{presentation['ppt_id']}/edit", json={"instruction": "x"})
    assert r.status_code == 400 and r.json()["success"] is False
    got = (await client.get(f"/api/projects/{presentation['project_id']}/ppts/{presentation['ppt_id']}")).json()
    assert got["version"] == 1 and got["title"] == "AI Overview"


async def test_edit_endpoint_rejects_an_empty_instruction(client, presentation):
    app.dependency_overrides[get_provider] = lambda: make_claude(lambda r: tool_use(SPEC, name="submit_pptx_edit"))
    r = await client.post(f"/api/projects/{presentation['project_id']}/ppts/{presentation['ppt_id']}/edit", json={"instruction": ""})
    assert r.status_code == 422


async def test_export_downloads_the_real_presentation_bytes(client, presentation):
    r = await client.get(f"/api/projects/{presentation['project_id']}/ppts/{presentation['ppt_id']}/export")
    assert r.status_code == 200
    assert r.headers["content-type"] == "application/vnd.openxmlformats-officedocument.presentationml.presentation"
    prs = PptxDocument(BytesIO(r.content))
    assert len(prs.slides) == 2


async def test_export_does_not_expose_filesystem_paths(client, presentation, tmp_path):
    r = await client.get(f"/api/projects/{presentation['project_id']}/ppts/{presentation['ppt_id']}")
    assert str(tmp_path) not in r.text and "storage" not in r.text.lower()
