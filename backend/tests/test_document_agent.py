import uuid

import httpx
import pytest

from app.agents.document_agent import DocumentAgent, DocumentAgentError
from app.schemas.document import DocumentSpecification
from app.services.workspace import WorkspaceManager
from tests.helpers import make_claude, tool_use

DOC_SPEC = {
    "title": "ML Notes", "subtitle": None, "description": "", "document_type": "notes", "author": None,
    "language": "en", "page_size": "A4", "orientation": "portrait",
    "sections": [{"heading": "Intro", "level": 1, "paragraphs": ["hello"], "bullets": [], "numbered": [],
                  "table": None, "quote": None, "code": None, "page_break_after": False}],
    "formats": ["pdf"], "output_filename": None,
}


def ws(tmp_path):
    return WorkspaceManager(tmp_path, max_files=20, max_file_size=5_000_000).create(uuid.uuid4(), category="documents")


async def test_derive_specification_uses_forced_tool_and_adds_requested_format():
    def handler(req):
        import json

        body = json.loads(req.content)
        assert body["tool_choice"] == {"type": "tool", "name": "submit_document_specification"}
        return tool_use({**DOC_SPEC, "formats": ["pdf"]}, name="submit_document_specification")

    agent = DocumentAgent(make_claude(handler))
    spec = await agent.derive_specification(title="ML notes", requirements=["cover supervised learning"], parameters={}, requested_format="docx")
    assert spec.title == "ML Notes"
    assert "docx" in spec.formats and "pdf" in spec.formats  # requested format is always included


async def test_derive_specification_does_not_duplicate_already_present_format():
    agent = DocumentAgent(make_claude(lambda r: tool_use(DOC_SPEC, name="submit_document_specification")))
    spec = await agent.derive_specification(title="x", requirements=[], parameters={}, requested_format="pdf")
    assert spec.formats == ["pdf"]


async def test_generate_and_validate_succeeds_for_pdf(tmp_path):
    agent = DocumentAgent(make_claude(lambda r: httpx.Response(200)))
    filename, v = agent.generate_and_validate(DocumentSpecification.model_validate(DOC_SPEC), "pdf", ws(tmp_path))
    assert filename.endswith(".pdf") and v.valid


async def test_generate_and_validate_succeeds_for_docx(tmp_path):
    agent = DocumentAgent(make_claude(lambda r: httpx.Response(200)))
    filename, v = agent.generate_and_validate(DocumentSpecification.model_validate(DOC_SPEC), "docx", ws(tmp_path))
    assert filename.endswith(".docx") and v.valid


async def test_generate_and_validate_raises_on_generation_failure(tmp_path, monkeypatch):
    from app.schemas.document import GenerationResult

    monkeypatch.setattr("app.agents.document_agent.generate", lambda fmt, spec, ws: GenerationResult(
        success=False, format=fmt, workspace_id=ws.workspace_id, message="disk full"
    ))
    agent = DocumentAgent(make_claude(lambda r: httpx.Response(200)))
    with pytest.raises(DocumentAgentError, match="disk full"):
        agent.generate_and_validate(DocumentSpecification.model_validate(DOC_SPEC), "pdf", ws(tmp_path))


async def test_edit_calls_forced_tool_and_returns_new_specification():
    updated = {**DOC_SPEC, "title": "ML Notes v2", "sections": [
        {**DOC_SPEC["sections"][0], "paragraphs": ["hello", "and a new paragraph"]}
    ]}

    def handler(req):
        import json

        body = json.loads(req.content)
        assert body["tool_choice"] == {"type": "tool", "name": "submit_document_edit"}
        return tool_use({"summary": "added a paragraph", "specification": updated}, name="submit_document_edit")

    agent = DocumentAgent(make_claude(handler))
    new_spec = await agent.edit("add a paragraph", DocumentSpecification.model_validate(DOC_SPEC))
    assert new_spec.title == "ML Notes v2" and len(new_spec.sections[0].paragraphs) == 2


async def test_edit_wraps_provider_failure():
    agent = DocumentAgent(make_claude(lambda r: httpx.Response(401, json={"error": {}})))
    with pytest.raises(DocumentAgentError) as exc_info:
        await agent.edit("do something", DocumentSpecification.model_validate(DOC_SPEC))
    assert exc_info.value.code == "EDIT_FAILED"
