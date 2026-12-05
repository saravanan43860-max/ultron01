import uuid

import httpx
import pytest

from app.repositories.project_repo import ProjectRepository
from app.repositories.website_repo import WebsiteRepository
from app.schemas.execution import ToolResult
from app.schemas.understanding import PlannedTask
from app.schemas.website import ExecResult
from app.services.workspace import WorkspaceManager
from app.tools.base import ToolContext
from app.tools.website_tool import WebsiteTool
from tests.helpers import make_claude, tool_use

SPEC = {
    "project_name": "Zenkart", "description": "Clothing shop", "pages": ["Home"], "sections": ["Home"],
    "features": [], "styling_requirements": [], "responsive": True, "accessibility_requirements": [],
    "dependencies": [], "assets": [], "color_preferences": [], "typography": None, "navigation": [],
    "functionality": [], "user_requirements": [], "requested_project_type": None,
}


class AlwaysOk:
    async def build(self, workspace, *, timeout):
        return ExecResult(ran=False)


def handler_for(payload, name):
    return lambda req: tool_use(payload, name=name)


@pytest.fixture
def workspaces(tmp_path):
    return WorkspaceManager(tmp_path, max_files=60, max_file_size=300_000)


@pytest.fixture
async def project(db_factory):
    async with db_factory() as s:
        return (await ProjectRepository(s).create("Zenkart Co", "website")).id


def ctx(project_id, task, provider, project_state=None):
    return ToolContext(project_id=project_id, conversation_id=uuid.uuid4(), task=task, provider=provider, project_state=project_state or {})


async def test_create_succeeds_and_returns_state_patch(db_factory, workspaces, project, monkeypatch):
    monkeypatch.setattr("app.agents.website_agent.executor_for", lambda pt: AlwaysOk())
    tool = WebsiteTool(workspaces, db_factory)
    task = PlannedTask(id="t1", kind="website", title="Portfolio site", requirements=["about page"])
    result = await tool.run(ctx(project, task, make_claude(handler_for(SPEC, "submit_specification"))))
    assert result.status == "succeeded"
    assert result.state_patch["website"]["project_type"] == "static"
    assert "index.html" in result.data["files"]

    async with db_factory() as s:
        sites = await WebsiteRepository(s).list_for_project(project)
        assert len(sites) == 1 and sites[0].status == "ready" and sites[0].name == "Zenkart"


async def test_missing_provider_fails_without_crashing(db_factory, workspaces, project):
    tool = WebsiteTool(workspaces, db_factory)
    task = PlannedTask(id="t1", kind="website", title="Site")
    result = await tool.run(ctx(project, task, None))
    assert result.status == "failed" and result.error_code == "PROVIDER_NOT_CONFIGURED"


async def test_second_website_request_with_no_prior_state_creates_a_new_site(db_factory, workspaces, project, monkeypatch):
    monkeypatch.setattr("app.agents.website_agent.executor_for", lambda pt: AlwaysOk())
    tool = WebsiteTool(workspaces, db_factory)
    task = PlannedTask(id="t1", kind="website", title="Create a portfolio site")
    result = await tool.run(ctx(project, task, make_claude(handler_for(SPEC, "submit_specification")), project_state={}))
    assert result.status == "succeeded" and "website_id" in result.data


async def test_followup_edit_request_modifies_existing_website(db_factory, workspaces, project, monkeypatch):
    monkeypatch.setattr("app.agents.website_agent.executor_for", lambda pt: AlwaysOk())
    tool = WebsiteTool(workspaces, db_factory)
    create_task = PlannedTask(id="t1", kind="website", title="Create a portfolio site")
    created = await tool.run(ctx(project, create_task, make_claude(handler_for(SPEC, "submit_specification"))))
    state = created.state_patch

    edit_plan = {"summary": "navbar", "files": [{"path": "styles.css", "content": "body{background:navy}"}]}
    edit_task = PlannedTask(id="t2", kind="website", title="Change the navbar to dark blue")
    edited = await tool.run(ctx(project, edit_task, make_claude(handler_for(edit_plan, "submit_edit")), project_state=state))

    assert edited.status == "succeeded" and edited.data["changed_files"] == ["styles.css"]
    ws = workspaces.open(project, state["website"]["workspace_id"])
    assert "navy" in ws.read_text("styles.css")
    async with db_factory() as s:
        sites = await WebsiteRepository(s).list_for_project(project)
        assert len(sites) == 1  # no second website was created


async def test_edit_with_invalid_result_marks_website_failed(db_factory, workspaces, project, monkeypatch):
    monkeypatch.setattr("app.agents.website_agent.executor_for", lambda pt: AlwaysOk())
    tool = WebsiteTool(workspaces, db_factory)
    created = await tool.run(ctx(project, PlannedTask(id="t1", kind="website", title="Create a site"),
                                  make_claude(handler_for(SPEC, "submit_specification"))))
    state = created.state_patch

    bad_edit = {"summary": "break it", "files": [{"path": "index.html", "content": ""}]}
    result = await tool.run(ctx(project, PlannedTask(id="t2", kind="website", title="change the hero section"),
                                 make_claude(handler_for(bad_edit, "submit_edit")), project_state=state))
    assert result.status == "failed" and result.error_code == "EDIT_INVALID"
