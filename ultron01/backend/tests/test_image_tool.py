import io
import uuid

import httpx
import pytest
from PIL import Image

from app.core.config import Settings
from app.repositories.image_repo import ImageRepository
from app.repositories.project_repo import ProjectRepository
from app.schemas.understanding import PlannedTask
from app.services.image_provider import GeneratedImage, ImageProvider
from app.services.workspace import WorkspaceManager
from app.tools.base import ToolContext
from app.tools.image_tool import ImageTool
from tests.helpers import make_claude, tool_use

SPEC = {
    "prompt": "A futuristic robot logo", "negative_prompt": None, "operation": "generate", "style": None,
    "width": 512, "height": 512, "number_of_images": 1, "output_format": "png", "input_image": None,
    "output_filename": None,
}


def real_png() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (512, 512), color=(1, 2, 3)).save(buf, format="PNG")
    return buf.getvalue()


class FakeImageProvider(ImageProvider):
    name = "fake"

    def __init__(self, images=None):
        self._images = images or [GeneratedImage(data=real_png(), format="png")]
        self.closed = False

    async def generate(self, spec):
        return self._images

    async def edit(self, spec, input_bytes):
        return self._images

    async def aclose(self):
        self.closed = True


def handler_for(payload, name):
    return lambda req: tool_use(payload, name=name)


@pytest.fixture
def workspaces(tmp_path):
    return WorkspaceManager(tmp_path, max_files=20, max_file_size=10_000_000)


@pytest.fixture
async def project(db_factory):
    async with db_factory() as s:
        return (await ProjectRepository(s).create("Brand Co", "image")).id


def make_tool(workspaces, db_factory, settings=None, **over):
    limits = dict(max_file_size=10_000_000, max_width=2048, max_height=2048, max_count=4, max_file_size_mb=10)
    limits.update(over)
    settings = settings or Settings(_env_file=None, image_provider="openai", image_api_key="k")
    return ImageTool(workspaces, db_factory, settings, **limits)


def ctx(project_id, task, provider, project_state=None):
    return ToolContext(project_id=project_id, conversation_id=uuid.uuid4(), task=task, provider=provider, project_state=project_state or {})


@pytest.fixture(autouse=True)
def fake_image_provider(monkeypatch):
    provider = FakeImageProvider()
    monkeypatch.setattr("app.tools.image_tool.build_image_provider", lambda settings: provider)
    return provider


async def created(tool, project, kind="image_generate"):
    task = PlannedTask(id="t1", kind=kind, title="Robot logo")
    return await tool.run(ctx(project, task, make_claude(handler_for(SPEC, "submit_image_specification"))))


async def test_create_succeeds_and_returns_state_patch(db_factory, workspaces, project):
    result = await created(make_tool(workspaces, db_factory), project)
    assert result.status == "succeeded"
    assert result.data["filenames"] == ["a-futuristic-robot-logo.png"]
    assert set(result.state_patch["image"]) == {"image_id", "workspace_id"}

    async with db_factory() as s:
        assets = await ImageRepository(s).list_for_project(project)
        assert len(assets) == 1 and assets[0].status == "ready" and assets[0].version == 1


async def test_logo_kind_also_creates_successfully(db_factory, workspaces, project):
    result = await created(make_tool(workspaces, db_factory), project, kind="logo")
    assert result.status == "succeeded"


async def test_create_writes_real_decodable_image_bytes(db_factory, workspaces, project):
    result = await created(make_tool(workspaces, db_factory), project)
    ws = workspaces.open(project, result.data["workspace_id"], category="images")
    Image.open(ws.resolve(result.data["filenames"][0])).verify()  # does not raise


async def test_missing_provider_fails_without_crashing(db_factory, workspaces, project):
    tool = make_tool(workspaces, db_factory)
    result = await tool.run(ctx(project, PlannedTask(id="t1", kind="image_generate", title="x"), None))
    assert result.status == "failed" and result.error_code == "PROVIDER_NOT_CONFIGURED"


async def test_unconfigured_image_provider_fails_cleanly(db_factory, workspaces, project, monkeypatch):
    from app.providers.base import ProviderError

    def raise_not_configured(settings):
        raise ProviderError("IMAGE_PROVIDER_NOT_CONFIGURED", "No image provider is configured.", status_code=503)

    monkeypatch.setattr("app.tools.image_tool.build_image_provider", raise_not_configured)
    tool = make_tool(workspaces, db_factory)
    result = await tool.run(ctx(project, PlannedTask(id="t1", kind="image_generate", title="x"),
                                 make_claude(lambda r: httpx.Response(200))))
    assert result.status == "failed" and result.error_code == "IMAGE_PROVIDER_NOT_CONFIGURED"


async def test_unusable_model_response_becomes_a_retryable_spec_failure(db_factory, workspaces, project):
    tool = make_tool(workspaces, db_factory)
    provider = make_claude(lambda r: httpx.Response(401, json={"error": {}}))
    result = await tool.run(ctx(project, PlannedTask(id="t1", kind="image_generate", title="x"), provider))
    assert result.status == "failed" and result.error_code == "SPEC_FAILED" and result.retryable is True


async def test_count_over_the_configured_limit_is_clamped_not_rejected(db_factory, workspaces, project, fake_image_provider):
    fake_image_provider._images = [GeneratedImage(data=real_png(), format="png") for _ in range(2)]
    tool = make_tool(workspaces, db_factory, max_count=2)
    result = await created(tool, project)
    assert result.status == "succeeded" and len(result.data["filenames"]) == 2


async def test_edit_action_edits_same_asset_bumps_version_and_keeps_history(db_factory, workspaces, project):
    tool = make_tool(workspaces, db_factory)
    created_result = await created(tool, project)
    state = created_result.state_patch

    edit_task = PlannedTask(id="t2", kind="image_edit", title="Remove the background", parameters={"action": "modify"})
    edited = await tool.run(ctx(project, edit_task, make_claude(handler_for(
        {"summary": "s", "specification": {**SPEC, "operation": "edit", "prompt": "Remove the background"}}, "submit_image_edit"
    )), project_state=state))
    assert edited.status == "succeeded" and edited.data["version"] == 2

    async with db_factory() as s:
        assets = await ImageRepository(s).list_for_project(project)
        assert len(assets) == 1 and assets[0].version == 2  # edited in place, not a new asset
        assert len(assets[0].last_result["filenames"]) == 2  # original + edited both retained


async def test_without_action_modify_a_new_image_is_created_not_an_edit(db_factory, workspaces, project):
    tool = make_tool(workspaces, db_factory)
    state = (await created(tool, project)).state_patch
    task = PlannedTask(id="t2", kind="image_generate", title="A different unrelated logo")
    result = await tool.run(ctx(project, task, make_claude(handler_for(SPEC, "submit_image_specification")), project_state=state))
    assert result.status == "succeeded" and result.data["image_id"] != state["image"]["image_id"]
    async with db_factory() as s:
        assert len(await ImageRepository(s).list_for_project(project)) == 2


async def test_edit_on_nonexistent_image_returns_not_found(db_factory, workspaces, project):
    tool = make_tool(workspaces, db_factory)
    stale = {"image": {"image_id": str(uuid.uuid4()), "workspace_id": "a" * 32}}
    task = PlannedTask(id="t1", kind="image_edit", title="edit", parameters={"action": "modify"})
    result = await tool.run(ctx(project, task, make_claude(lambda r: httpx.Response(200)), project_state=stale))
    assert result.status == "failed" and result.error_code == "IMAGE_NOT_FOUND"


async def test_invalid_image_bytes_from_provider_fail_the_task_and_persist_nothing(db_factory, workspaces, project, fake_image_provider):
    fake_image_provider._images = [GeneratedImage(data=b"garbage", format="png")]
    tool = make_tool(workspaces, db_factory)
    result = await created(tool, project)
    assert result.status == "failed" and result.error_code == "IMAGE_INVALID"
    async with db_factory() as s:
        assert await ImageRepository(s).list_for_project(project) == []


async def test_image_provider_is_always_closed_after_use(db_factory, workspaces, project, fake_image_provider):
    await created(make_tool(workspaces, db_factory), project)
    assert fake_image_provider.closed is True
