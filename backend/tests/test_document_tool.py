import uuid

import httpx
import pytest

from app.repositories.document_repo import DocumentRepository
from app.repositories.project_repo import ProjectRepository
from app.schemas.understanding import PlannedTask
from app.services.workspace import WorkspaceManager
from app.tools.base import ToolContext
from app.tools.document_tool import DocumentTool
from tests.helpers import make_claude, tool_use

FULL_SPEC = {
    "title": "ML Notes", "subtitle": None, "description": "", "document_type": "notes", "author": None,
    "language": "en", "page_size": "A4", "orientation": "portrait",
    "sections": [{"heading": "Intro", "level": 1, "paragraphs": ["hello"], "bullets": [], "numbered": [],
                  "table": None, "quote": None, "code": None, "page_break_after": False}],
    "formats": ["pdf"], "output_filename": None,
}


def handler_for(payload, name):
    return lambda req: tool_use(payload, name=name)


@pytest.fixture
def workspaces(tmp_path):
    return WorkspaceManager(tmp_path, max_files=20, max_file_size=5_000_000)


@pytest.fixture
async def project(db_factory):
    async with db_factory() as s:
        return (await ProjectRepository(s).create("Study Co", "document")).id


def make_tool(workspaces, db_factory):
    return DocumentTool(workspaces, db_factory, max_file_size=5_000_000, max_sections=50, max_table_rows=50, max_table_cols=12)


def ctx(project_id, task, provider, project_state=None):
    return ToolContext(project_id=project_id, conversation_id=uuid.uuid4(), task=task, provider=provider, project_state=project_state or {})


async def test_create_pdf_succeeds_and_returns_state_patch(db_factory, workspaces, project):
    tool = make_tool(workspaces, db_factory)
    task = PlannedTask(id="t1", kind="pdf", title="Notes about ML", requirements=["cover supervised learning"])
    result = await tool.run(ctx(project, task, make_claude(handler_for(FULL_SPEC, "submit_document_specification"))))
    assert result.status == "succeeded"
    assert result.data["format"] == "pdf" and result.data["filename"].endswith(".pdf")
    assert result.state_patch["document"]["formats"] == ["pdf"]

    async with db_factory() as s:
        docs = await DocumentRepository(s).list_for_project(project)
        assert len(docs) == 1 and docs[0].status == "ready" and docs[0].formats_generated == ["pdf"]


async def test_create_docx_succeeds(db_factory, workspaces, project):
    tool = make_tool(workspaces, db_factory)
    task = PlannedTask(id="t1", kind="docx", title="Resume")
    result = await tool.run(ctx(project, task, make_claude(handler_for({**FULL_SPEC, "formats": ["docx"]}, "submit_document_specification"))))
    assert result.status == "succeeded" and result.data["format"] == "docx"


async def test_missing_provider_fails_without_crashing(db_factory, workspaces, project):
    tool = make_tool(workspaces, db_factory)
    result = await tool.run(ctx(project, PlannedTask(id="t1", kind="pdf", title="Notes"), None))
    assert result.status == "failed" and result.error_code == "PROVIDER_NOT_CONFIGURED"


async def test_second_format_task_adds_format_to_same_document_not_a_new_one(db_factory, workspaces, project):
    tool = make_tool(workspaces, db_factory)
    created = await tool.run(ctx(project, PlannedTask(id="t1", kind="pdf", title="Notes"),
                                  make_claude(handler_for(FULL_SPEC, "submit_document_specification"))))
    state = created.state_patch

    docx_task = PlannedTask(id="t2", kind="docx", title="Notes")
    result = await tool.run(ctx(project, docx_task, make_claude(handler_for(FULL_SPEC, "submit_document_specification")),
                                 project_state=state))
    assert result.status == "succeeded" and result.data["format"] == "docx"
    assert sorted(result.state_patch["document"]["formats"]) == ["docx", "pdf"]

    async with db_factory() as s:
        docs = await DocumentRepository(s).list_for_project(project)
        assert len(docs) == 1 and sorted(docs[0].formats_generated) == ["docx", "pdf"]


async def test_edit_action_regenerates_all_tracked_formats_and_bumps_version(db_factory, workspaces, project):
    tool = make_tool(workspaces, db_factory)
    created = await tool.run(ctx(project, PlannedTask(id="t1", kind="pdf", title="Notes"),
                                  make_claude(handler_for(FULL_SPEC, "submit_document_specification"))))
    state = created.state_patch

    updated = {**FULL_SPEC, "title": "ML Notes v2"}
    edit_task = PlannedTask(id="t2", kind="pdf", title="Add a conclusion", parameters={"action": "modify"})
    edited = await tool.run(ctx(project, edit_task,
                                 make_claude(handler_for({"summary": "s", "specification": updated}, "submit_document_edit")),
                                 project_state=state))
    assert edited.status == "succeeded" and edited.data["version"] == 2
    assert "pdf" in edited.data["filenames"]

    async with db_factory() as s:
        docs = await DocumentRepository(s).list_for_project(project)
        assert docs[0].version == 2 and docs[0].spec["title"] == "ML Notes v2"


async def test_edit_on_nonexistent_document_returns_document_not_found(db_factory, workspaces, project):
    tool = make_tool(workspaces, db_factory)
    fake_state = {"document": {"document_id": str(uuid.uuid4()), "workspace_id": "a" * 32, "formats": ["pdf"]}}
    task = PlannedTask(id="t1", kind="pdf", title="edit", parameters={"action": "modify"})
    result = await tool.run(ctx(project, task, make_claude(lambda r: httpx.Response(200)), project_state=fake_state))
    assert result.status == "failed" and result.error_code == "DOCUMENT_NOT_FOUND"
