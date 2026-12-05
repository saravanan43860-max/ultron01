import uuid

import pytest

from app.api.deps import get_provider, get_workspace_manager
from app.main import app
from app.services.executors import ExecResult
from app.services.workspace import WorkspaceManager
from tests.helpers import make_claude, tool_use

SPEC = {
    "project_name": "Zenkart", "description": "", "pages": ["Home"], "sections": ["Home"], "features": [],
    "styling_requirements": [], "responsive": True, "accessibility_requirements": [], "dependencies": [],
    "assets": [], "color_preferences": [], "typography": None, "navigation": [], "functionality": [],
    "user_requirements": [], "requested_project_type": None,
}


class AlwaysOk:
    async def build(self, workspace, *, timeout):
        return ExecResult(ran=False)


@pytest.fixture(autouse=True)
def workspace_root(tmp_path, monkeypatch):
    """Every website test writes into a throwaway tmp_path, never into the real repo's storage/ directory."""
    app.dependency_overrides[get_workspace_manager] = lambda: WorkspaceManager(tmp_path, max_files=60, max_file_size=300_000)
    monkeypatch.setattr("app.agents.website_agent.executor_for", lambda pt: AlwaysOk())
    yield
    app.dependency_overrides.pop(get_workspace_manager, None)


async def new_project(client) -> str:
    return (await client.post("/api/projects", json={"name": "Zenkart"})).json()["id"]


@pytest.fixture
async def website(client, db_factory, tmp_path):
    """Creates one real website end-to-end through WebsiteTool, then exposes (project_id, website_id)."""
    from app.repositories.project_repo import ProjectRepository
    from app.schemas.understanding import PlannedTask
    from app.tools.base import ToolContext
    from app.tools.website_tool import WebsiteTool

    workspaces = WorkspaceManager(tmp_path, max_files=60, max_file_size=300_000)
    async with db_factory() as s:
        project = await ProjectRepository(s).create("Zenkart", "website")
    tool = WebsiteTool(workspaces, db_factory)
    task = PlannedTask(id="t1", kind="website", title="Portfolio site")
    result = await tool.run(ToolContext(project_id=project.id, conversation_id=uuid.uuid4(), task=task,
                                         provider=make_claude(lambda r: tool_use(SPEC, name="submit_specification"))))
    assert result.status == "succeeded", result.message
    return {"project_id": str(project.id), "website_id": result.data["website_id"], "workspace_id": result.data["workspace_id"]}


async def test_list_and_get_website(client, website):
    listed = (await client.get(f"/api/projects/{website['project_id']}/websites")).json()
    assert len(listed) == 1 and listed[0]["project_type"] == "static" and "index.html" in listed[0]["files"]

    got = (await client.get(f"/api/projects/{website['project_id']}/websites/{website['website_id']}")).json()
    assert got["status"] == "ready" and got["name"] == "Zenkart"


async def test_get_website_404_for_wrong_project(client, website):
    other = await new_project(client)
    r = await client.get(f"/api/projects/{other}/websites/{website['website_id']}")
    assert r.status_code == 404


async def test_validate_endpoint_reflects_current_files(client, website):
    result = (await client.post(f"/api/projects/{website['project_id']}/websites/{website['website_id']}/validate")).json()
    assert result["valid"] is True and result["issues"] == []


async def test_edit_endpoint_updates_files(client, website):
    app.dependency_overrides[get_provider] = lambda: make_claude(
        lambda r: tool_use({"summary": "s", "files": [{"path": "styles.css", "content": "body{background:navy}"}]}, name="submit_edit")
    )
    r = await client.post(f"/api/projects/{website['project_id']}/websites/{website['website_id']}/edit",
                           json={"instruction": "make the navbar dark blue"})
    assert r.status_code == 200 and r.json()["status"] == "ready"


async def test_export_creates_a_real_zip(client, website, tmp_path):
    import zipfile

    r = await client.get(f"/api/projects/{website['project_id']}/websites/{website['website_id']}/export")
    body = r.json()
    assert body["success"] is True and body["zip_path"] and body["size"] > 0
    with zipfile.ZipFile(body["zip_path"]) as zf:
        assert "index.html" in zf.namelist()


async def test_preview_ready_for_static_site(client, website):
    r = await client.get(f"/api/projects/{website['project_id']}/websites/{website['website_id']}/preview")
    body = r.json()
    assert body["status"] == "ready" and body["preview_url"].endswith("/preview/index.html")

    page = await client.get(body["preview_url"])
    assert page.status_code == 200 and b"<html" in page.content.lower()


async def test_preview_path_traversal_is_rejected(client, website):
    r = await client.get(f"/api/projects/{website['project_id']}/websites/{website['website_id']}/preview/../../../etc/passwd")
    assert r.status_code in (400, 404)


async def test_preview_unavailable_when_not_ready(client, db_factory, tmp_path):
    from app.models import Website
    from app.repositories.project_repo import ProjectRepository

    async with db_factory() as s:
        project = await ProjectRepository(s).create("P", "website")
        site = Website(project_id=project.id, name="X", project_type="react", status="ready", workspace_id="a" * 32, spec={}, last_result={})
        s.add(site)
        await s.commit()
        await s.refresh(site)

    r = await client.get(f"/api/projects/{project.id}/websites/{site.id}/preview")
    assert r.json()["status"] == "unavailable"


async def test_websites_endpoint_404_for_unknown_project(client):
    assert (await client.get(f"/api/projects/{uuid.uuid4()}/websites")).status_code == 404
