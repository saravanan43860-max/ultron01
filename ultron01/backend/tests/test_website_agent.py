import uuid

import httpx
import pytest

from app.agents.website_agent import WebsiteAgent, WebsiteAgentError
from app.schemas.website import ExecResult, WebsiteSpecification
from app.services.workspace import WorkspaceManager
from tests.helpers import make_claude, tool_use

SPEC = {
    "project_name": "Zenkart", "description": "Clothing shop", "pages": ["Home", "About", "Contact"],
    "sections": ["Home", "About", "Contact"], "features": [], "styling_requirements": [], "responsive": True,
    "accessibility_requirements": [], "dependencies": [], "assets": [], "color_preferences": [], "typography": None,
    "navigation": [], "functionality": [], "user_requirements": ["black and orange theme"], "requested_project_type": None,
}


def ws(tmp_path):
    return WorkspaceManager(tmp_path, max_files=60, max_file_size=300_000).create(uuid.uuid4())


class AlwaysOk:
    async def build(self, workspace, *, timeout):
        return ExecResult(ran=False)


class AlwaysFails:
    def __init__(self):
        self.calls = 0

    async def build(self, workspace, *, timeout):
        self.calls += 1
        return ExecResult(ran=True, exit_code=1, stderr="boom")


async def test_derive_specification_calls_the_provider_with_forced_tool():
    def handler(req):
        import json

        body = json.loads(req.content)
        assert body["tool_choice"] == {"type": "tool", "name": "submit_specification"}
        return tool_use(SPEC, name="submit_specification")

    agent = WebsiteAgent(make_claude(handler))
    spec = await agent.derive_specification(title="Clothing shop site", requirements=["black and orange theme"], parameters={})
    assert spec.project_name == "Zenkart" and spec.user_requirements == ["black and orange theme"]


async def test_generate_and_verify_succeeds_for_static_site(tmp_path):
    agent = WebsiteAgent(make_claude(lambda r: httpx.Response(200)), executor_factory=lambda pt: AlwaysOk(), max_fix_attempts=2)
    project_type, outcome = await agent.generate_and_verify(WebsiteSpecification(project_name="Zenkart"), ws(tmp_path))
    assert project_type == "static" and outcome.status == "ready" and outcome.validation.valid and outcome.fix_attempts == []


async def test_auto_fix_repairs_a_deleted_required_file(tmp_path):
    workspace = ws(tmp_path)
    agent = WebsiteAgent(make_claude(lambda r: httpx.Response(200)), executor_factory=lambda pt: AlwaysOk())
    project_type, outcome = await agent.generate_and_verify(WebsiteSpecification(project_name="Zenkart"), workspace)
    assert outcome.status == "ready"
    (workspace.path / "styles.css").unlink()  # simulate external damage after generation

    from app.services.website_validator import validate

    assert not validate(project_type, workspace).valid
    await agent._auto_fix(WebsiteSpecification(project_name="Zenkart"), workspace, validate(project_type, workspace), project_type)
    assert validate(project_type, workspace).valid


async def test_fix_attempts_are_bounded_and_recorded(tmp_path):
    executor = AlwaysFails()
    agent = WebsiteAgent(make_claude(lambda r: httpx.Response(200)), executor_factory=lambda pt: executor, max_fix_attempts=2)
    _, outcome = await agent.generate_and_verify(WebsiteSpecification(project_name="Zenkart"), ws(tmp_path))
    assert outcome.status == "failed"
    assert len(outcome.fix_attempts) == 2  # never exceeds WEBSITE_MAX_FIX_ATTEMPTS
    assert executor.calls == 3  # 1 initial build + 2 rebuilds after fix attempts
    assert [a.attempt for a in outcome.fix_attempts] == [1, 2]


async def test_zero_fix_attempts_means_no_retry(tmp_path):
    executor = AlwaysFails()
    agent = WebsiteAgent(make_claude(lambda r: httpx.Response(200)), executor_factory=lambda pt: executor, max_fix_attempts=0)
    _, outcome = await agent.generate_and_verify(WebsiteSpecification(project_name="Zenkart"), ws(tmp_path))
    assert outcome.status == "failed" and outcome.fix_attempts == [] and executor.calls == 1


async def test_generation_failure_raises_agent_error(tmp_path, monkeypatch):
    def broken_generate(project_type, spec, workspace):
        from app.schemas.website import GenerationResult

        return GenerationResult(success=False, project_type=project_type, workspace_id=workspace.workspace_id, message="disk full")

    monkeypatch.setattr("app.agents.website_agent.generate", broken_generate)
    agent = WebsiteAgent(make_claude(lambda r: httpx.Response(200)))
    with pytest.raises(WebsiteAgentError, match="disk full"):
        await agent.generate_and_verify(WebsiteSpecification(project_name="Zenkart"), ws(tmp_path))


async def test_edit_applies_returned_files_and_respects_workspace_limits(tmp_path):
    workspace = ws(tmp_path)
    agent = WebsiteAgent(make_claude(lambda r: httpx.Response(200)), executor_factory=lambda pt: AlwaysOk())
    await agent.generate_and_verify(WebsiteSpecification(project_name="Zenkart"), workspace)

    edit_plan = {"summary": "darken navbar", "files": [{"path": "styles.css", "content": "body{background:navy}"}]}

    def handler(req):
        import json

        body = json.loads(req.content)
        assert body["tool_choice"] == {"type": "tool", "name": "submit_edit"}
        return tool_use(edit_plan, name="submit_edit")

    edit_agent = WebsiteAgent(make_claude(handler))
    changed = await edit_agent.edit("make the navbar dark blue", workspace, "static")
    assert changed == ["styles.css"] and "navy" in workspace.read_text("styles.css")


async def test_edit_rejects_path_traversal_from_the_model(tmp_path):
    workspace = ws(tmp_path)
    agent = WebsiteAgent(make_claude(lambda r: httpx.Response(200)), executor_factory=lambda pt: AlwaysOk())
    await agent.generate_and_verify(WebsiteSpecification(project_name="Zenkart"), workspace)

    malicious = {"summary": "escape", "files": [{"path": "../../etc/passwd", "content": "pwned"}]}
    edit_agent = WebsiteAgent(make_claude(lambda r: tool_use(malicious, name="submit_edit")))
    with pytest.raises(WebsiteAgentError, match="EDIT_REJECTED|traversal"):
        await edit_agent.edit("escape the sandbox", workspace, "static")


async def test_edit_on_empty_workspace_is_rejected(tmp_path):
    agent = WebsiteAgent(make_claude(lambda r: httpx.Response(200)))
    with pytest.raises(WebsiteAgentError) as exc_info:
        await agent.edit("do something", ws(tmp_path), "static")
    assert exc_info.value.code == "WEBSITE_EMPTY"
    assert "no files to edit" in exc_info.value.message
