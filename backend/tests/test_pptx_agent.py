import json
import uuid

import httpx
import pytest

from app.agents.pptx_agent import PptxAgent, PptxAgentError
from app.schemas.pptx import PresentationSpecification
from app.services.workspace import WorkspaceManager
from tests.helpers import make_claude, tool_use

PPTX_SPEC = {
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


def ws(tmp_path):
    return WorkspaceManager(tmp_path, max_files=20, max_file_size=20_000_000).create(uuid.uuid4(), category="presentations")


async def test_derive_specification_uses_forced_tool():
    def handler(req):
        body = json.loads(req.content)
        assert body["tool_choice"] == {"type": "tool", "name": "submit_pptx_specification"}
        assert "AI for beginners" in body["messages"][0]["content"]
        return tool_use(PPTX_SPEC, name="submit_pptx_specification")

    agent = PptxAgent(make_claude(handler))
    spec = await agent.derive_specification(title="AI for beginners", requirements=["10 slides"], parameters={})
    assert spec.title == "AI Overview" and len(spec.slides) == 2


def test_generate_and_validate_succeeds(tmp_path):
    agent = PptxAgent(make_claude(lambda r: httpx.Response(200)))
    filename, v = agent.generate_and_validate(PresentationSpecification.model_validate(PPTX_SPEC), ws(tmp_path))
    assert filename.endswith(".pptx") and v.valid


def test_generate_and_validate_raises_on_slide_limit_violation(tmp_path):
    agent = PptxAgent(make_claude(lambda r: httpx.Response(200)), max_slides=1)
    with pytest.raises(PptxAgentError) as exc_info:
        agent.generate_and_validate(PresentationSpecification.model_validate(PPTX_SPEC), ws(tmp_path))
    assert exc_info.value.code == "GENERATION_FAILED" and "slide" in exc_info.value.message


def test_generate_and_validate_raises_on_generation_failure(tmp_path, monkeypatch):
    from app.schemas.pptx import GenerationResult

    monkeypatch.setattr("app.agents.pptx_agent.generate_pptx", lambda *a, **k: GenerationResult(
        success=False, workspace_id="x", message="disk full"))
    agent = PptxAgent(make_claude(lambda r: httpx.Response(200)))
    with pytest.raises(PptxAgentError, match="disk full"):
        agent.generate_and_validate(PresentationSpecification.model_validate(PPTX_SPEC), ws(tmp_path))


async def test_edit_uses_forced_tool_and_returns_new_specification():
    updated = {**PPTX_SPEC, "slides": [*PPTX_SPEC["slides"], {
        "layout": "section", "title": "New Section", "subtitle": None, "body": [], "notes": None, "table": None,
        "chart": None, "diagram_steps": [], "left_column": [], "right_column": [], "quote": None,
        "quote_author": None, "image_path": None,
    }]}

    def handler(req):
        body = json.loads(req.content)
        assert body["tool_choice"] == {"type": "tool", "name": "submit_pptx_edit"}
        return tool_use({"summary": "added slide", "specification": updated}, name="submit_pptx_edit")

    agent = PptxAgent(make_claude(handler))
    new_spec = await agent.edit("Add a section slide", PresentationSpecification.model_validate(PPTX_SPEC))
    assert len(new_spec.slides) == 3 and new_spec.slides[2].title == "New Section"


async def test_edit_wraps_provider_failure():
    agent = PptxAgent(make_claude(lambda r: httpx.Response(401, json={"error": {}})))
    with pytest.raises(PptxAgentError) as exc_info:
        await agent.edit("do something", PresentationSpecification.model_validate(PPTX_SPEC))
    assert exc_info.value.code == "EDIT_FAILED"
