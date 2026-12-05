import uuid

import httpx
import pytest
from pptx import Presentation as PptxDocument

from app.repositories.pptx_repo import PptxRepository
from app.repositories.project_repo import ProjectRepository
from app.schemas.understanding import PlannedTask
from app.services.workspace import WorkspaceManager
from app.tools.base import ToolContext
from app.tools.pptx_tool import PptxTool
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


def handler_for(payload, name):
    return lambda req: tool_use(payload, name=name)


@pytest.fixture
def workspaces(tmp_path):
    return WorkspaceManager(tmp_path, max_files=20, max_file_size=20_000_000)


@pytest.fixture
async def project(db_factory):
    async with db_factory() as s:
        return (await ProjectRepository(s).create("College Co", "presentation")).id


def make_tool(workspaces, db_factory, **over):
    limits = dict(max_file_size=20_000_000, max_slides=100)
    limits.update(over)
    return PptxTool(workspaces, db_factory, **limits)


def ctx(project_id, task, provider, project_state=None):
    return ToolContext(project_id=project_id, conversation_id=uuid.uuid4(), task=task, provider=provider, project_state=project_state or {})


async def created(tool, project):
    task = PlannedTask(id="t1", kind="pptx", title="AI overview deck")
    return await tool.run(ctx(project, task, make_claude(handler_for(SPEC, "submit_pptx_specification"))))


async def test_create_succeeds_and_returns_state_patch(db_factory, workspaces, project):
    result = await created(make_tool(workspaces, db_factory), project)
    assert result.status == "succeeded"
    assert result.data["filename"] == "ai-overview.pptx" and result.data["slide_count"] == 2
    assert set(result.state_patch["pptx"]) == {"presentation_id", "workspace_id"}

    async with db_factory() as s:
        decks = await PptxRepository(s).list_for_project(project)
        assert len(decks) == 1 and decks[0].status == "ready" and decks[0].version == 1 and decks[0].slide_count == 2


async def test_create_writes_a_real_openable_presentation(db_factory, workspaces, project):
    result = await created(make_tool(workspaces, db_factory), project)
    ws = workspaces.open(project, result.data["workspace_id"], category="presentations")
    prs = PptxDocument(str(ws.resolve(result.data["filename"])))
    assert len(prs.slides) == 2


async def test_missing_provider_fails_without_crashing(db_factory, workspaces, project):
    tool = make_tool(workspaces, db_factory)
    result = await tool.run(ctx(project, PlannedTask(id="t1", kind="pptx", title="x"), None))
    assert result.status == "failed" and result.error_code == "PROVIDER_NOT_CONFIGURED"


async def test_unusable_model_response_becomes_a_retryable_spec_failure(db_factory, workspaces, project):
    tool = make_tool(workspaces, db_factory)
    provider = make_claude(lambda r: httpx.Response(401, json={"error": {}}))
    result = await tool.run(ctx(project, PlannedTask(id="t1", kind="pptx", title="x"), provider))
    assert result.status == "failed" and result.error_code == "SPEC_FAILED" and result.retryable is True


async def test_presentation_over_the_configured_limit_fails_cleanly_and_persists_nothing(db_factory, workspaces, project):
    tool = make_tool(workspaces, db_factory, max_slides=1)
    result = await created(tool, project)
    assert result.status == "failed" and result.error_code == "GENERATION_FAILED" and "slide" in result.message
    async with db_factory() as s:
        assert await PptxRepository(s).list_for_project(project) == []


async def test_edit_updates_same_presentation_bumps_version_and_syncs_title(db_factory, workspaces, project):
    tool = make_tool(workspaces, db_factory)
    state = (await created(tool, project)).state_patch

    updated = {**SPEC, "title": "AI Deep Dive"}
    task = PlannedTask(id="t2", kind="pptx", title="Retitle the deck", parameters={"action": "modify"})
    edited = await tool.run(ctx(project, task, make_claude(handler_for({"summary": "s", "specification": updated}, "submit_pptx_edit")),
                                 project_state=state))
    assert edited.status == "succeeded" and edited.data["version"] == 2

    async with db_factory() as s:
        decks = await PptxRepository(s).list_for_project(project)
        assert len(decks) == 1  # edited in place, not a second presentation
        assert decks[0].version == 2 and decks[0].title == "AI Deep Dive"


async def test_edit_keeps_the_same_filename_even_when_title_changes(db_factory, workspaces, project):
    tool = make_tool(workspaces, db_factory)
    first = await created(tool, project)
    state = first.state_patch
    original_name = first.data["filename"]

    retitled = {**SPEC, "title": "A Totally Different Title"}
    task = PlannedTask(id="t2", kind="pptx", title="Change the title", parameters={"action": "modify"})
    edited = await tool.run(ctx(project, task, make_claude(handler_for({"summary": "s", "specification": retitled}, "submit_pptx_edit")),
                                 project_state=state))
    assert edited.data["filename"] == original_name

    ws = workspaces.open(project, state["pptx"]["workspace_id"], category="presentations")
    assert [f for f in ws.list_files() if f.endswith(".pptx")] == [original_name]


async def test_without_action_modify_an_existing_presentation_is_not_edited(db_factory, workspaces, project):
    tool = make_tool(workspaces, db_factory)
    state = (await created(tool, project)).state_patch
    task = PlannedTask(id="t2", kind="pptx", title="A brand new pitch deck")
    result = await tool.run(ctx(project, task, make_claude(handler_for({**SPEC, "title": "Pitch Deck"}, "submit_pptx_specification")),
                                 project_state=state))
    assert result.status == "succeeded" and result.data["presentation_id"] != state["pptx"]["presentation_id"]
    async with db_factory() as s:
        assert len(await PptxRepository(s).list_for_project(project)) == 2


async def test_edit_on_nonexistent_presentation_returns_not_found(db_factory, workspaces, project):
    tool = make_tool(workspaces, db_factory)
    stale = {"pptx": {"presentation_id": str(uuid.uuid4()), "workspace_id": "a" * 32}}
    task = PlannedTask(id="t1", kind="pptx", title="edit", parameters={"action": "modify"})
    result = await tool.run(ctx(project, task, make_claude(lambda r: httpx.Response(200)), project_state=stale))
    assert result.status == "failed" and result.error_code == "PRESENTATION_NOT_FOUND"


async def test_failed_edit_leaves_the_stored_presentation_untouched(db_factory, workspaces, project):
    tool = make_tool(workspaces, db_factory)
    state = (await created(tool, project)).state_patch
    task = PlannedTask(id="t2", kind="pptx", title="edit", parameters={"action": "modify"})
    result = await tool.run(ctx(project, task, make_claude(lambda r: httpx.Response(401, json={"error": {}})), project_state=state))
    assert result.status == "failed" and result.error_code == "EDIT_FAILED"
    async with db_factory() as s:
        deck = (await PptxRepository(s).list_for_project(project))[0]
        assert deck.version == 1 and deck.title == "AI Overview"
