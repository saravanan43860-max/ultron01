import uuid

import pytest

from app.api.deps import get_provider, get_workspace_manager
from app.main import app
from app.services.workspace import WorkspaceManager
from tests.helpers import make_claude, tool_use

FULL_SPEC = {
    "title": "ML Notes", "subtitle": None, "description": "", "document_type": "notes", "author": None,
    "language": "en", "page_size": "A4", "orientation": "portrait",
    "sections": [{"heading": "Intro", "level": 1, "paragraphs": ["hello"], "bullets": [], "numbered": [],
                  "table": None, "quote": None, "code": None, "page_break_after": False}],
    "formats": ["pdf"], "output_filename": None,
}


@pytest.fixture(autouse=True)
def workspace_root(tmp_path):
    app.dependency_overrides[get_workspace_manager] = lambda: WorkspaceManager(tmp_path, max_files=20, max_file_size=5_000_000)
    yield
    app.dependency_overrides.pop(get_workspace_manager, None)


async def new_project(client) -> str:
    return (await client.post("/api/projects", json={"name": "Study Co"})).json()["id"]


@pytest.fixture
async def document(client, db_factory, tmp_path):
    from app.repositories.project_repo import ProjectRepository
    from app.schemas.understanding import PlannedTask
    from app.tools.base import ToolContext
    from app.tools.document_tool import DocumentTool

    workspaces = WorkspaceManager(tmp_path, max_files=20, max_file_size=5_000_000)
    async with db_factory() as s:
        project = await ProjectRepository(s).create("Study Co", "document")
    tool = DocumentTool(workspaces, db_factory, max_file_size=5_000_000, max_sections=50, max_table_rows=50, max_table_cols=12)
    task = PlannedTask(id="t1", kind="pdf", title="Notes about ML")
    result = await tool.run(ToolContext(project_id=project.id, conversation_id=uuid.uuid4(), task=task,
                                         provider=make_claude(lambda r: tool_use(FULL_SPEC, name="submit_document_specification"))))
    assert result.status == "succeeded", result.message
    return {"project_id": str(project.id), "document_id": result.data["document_id"]}


async def test_list_and_get_document(client, document):
    listed = (await client.get(f"/api/projects/{document['project_id']}/documents")).json()
    assert len(listed) == 1 and listed[0]["document_type"] == "notes" and listed[0]["formats"] == ["pdf"]

    got = (await client.get(f"/api/projects/{document['project_id']}/documents/{document['document_id']}")).json()
    assert got["status"] == "ready" and got["title"] == "ML Notes" and got["version"] == 1


async def test_get_document_404_for_wrong_project(client, document):
    other = await new_project(client)
    r = await client.get(f"/api/projects/{other}/documents/{document['document_id']}")
    assert r.status_code == 404


async def test_validate_endpoint_reflects_generated_formats(client, document):
    result = (await client.post(f"/api/projects/{document['project_id']}/documents/{document['document_id']}/validate")).json()
    assert result["pdf"]["valid"] is True and result["pdf"]["issues"] == []


async def test_edit_endpoint_updates_and_bumps_version(client, document):
    updated = {**FULL_SPEC, "title": "ML Notes v2"}
    app.dependency_overrides[get_provider] = lambda: make_claude(
        lambda r: tool_use({"summary": "s", "specification": updated}, name="submit_document_edit")
    )
    r = await client.post(f"/api/projects/{document['project_id']}/documents/{document['document_id']}/edit",
                           json={"instruction": "add a conclusion"})
    body = r.json()
    assert r.status_code == 200 and body["title"] == "ML Notes v2" and body["version"] == 2


async def test_export_downloads_the_real_pdf_bytes(client, document):
    r = await client.get(f"/api/projects/{document['project_id']}/documents/{document['document_id']}/export/pdf")
    assert r.status_code == 200
    assert r.content.startswith(b"%PDF-")
    assert r.headers["content-type"] == "application/pdf"


async def test_export_rejects_a_format_never_generated(client, document):
    r = await client.get(f"/api/projects/{document['project_id']}/documents/{document['document_id']}/export/docx")
    assert r.status_code == 400 and r.json()["error_code"] == "UNSUPPORTED_FORMAT"


async def test_export_rejects_an_invalid_format_value(client, document):
    r = await client.get(f"/api/projects/{document['project_id']}/documents/{document['document_id']}/export/xlsx")
    assert r.status_code == 422  # not a valid DocumentFormat at all


async def test_documents_endpoint_404_for_unknown_project(client):
    assert (await client.get(f"/api/projects/{uuid.uuid4()}/documents")).status_code == 404


async def test_get_document_404_for_unknown_document(client, document):
    r = await client.get(f"/api/projects/{document['project_id']}/documents/{uuid.uuid4()}")
    assert r.status_code == 404
