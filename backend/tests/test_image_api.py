import io
import uuid

import pytest
from PIL import Image

from app.api.deps import get_provider, get_workspace_manager
from app.main import app
from app.services.image_provider import GeneratedImage, ImageProvider
from app.services.workspace import WorkspaceManager
from tests.helpers import make_claude, tool_use

SPEC = {
    "prompt": "A futuristic robot logo", "negative_prompt": None, "operation": "generate", "style": None,
    "width": 512, "height": 512, "number_of_images": 1, "output_format": "png", "input_image": None,
    "output_filename": None,
}


def real_png() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (512, 512), color=(4, 5, 6)).save(buf, format="PNG")
    return buf.getvalue()


class FakeImageProvider(ImageProvider):
    name = "fake"

    def __init__(self):
        self._images = [GeneratedImage(data=real_png(), format="png")]

    async def generate(self, spec):
        return self._images

    async def edit(self, spec, input_bytes):
        return self._images


@pytest.fixture(autouse=True)
def workspace_root(tmp_path, monkeypatch):
    app.dependency_overrides[get_workspace_manager] = lambda: WorkspaceManager(tmp_path, max_files=20, max_file_size=10_000_000)
    monkeypatch.setattr("app.tools.image_tool.build_image_provider", lambda settings: FakeImageProvider())
    monkeypatch.setattr("app.api.routes.images.build_image_provider", lambda settings: FakeImageProvider())
    yield
    app.dependency_overrides.pop(get_workspace_manager, None)


async def new_project(client) -> str:
    return (await client.post("/api/projects", json={"name": "Brand Co"})).json()["id"]


@pytest.fixture
async def image(client, db_factory, tmp_path):
    from app.repositories.project_repo import ProjectRepository
    from app.schemas.understanding import PlannedTask
    from app.tools.base import ToolContext
    from app.tools.image_tool import ImageTool
    from app.core.config import Settings

    workspaces = WorkspaceManager(tmp_path, max_files=20, max_file_size=10_000_000)
    async with db_factory() as s:
        project = await ProjectRepository(s).create("Brand Co", "image")
    settings = Settings(_env_file=None, image_provider="openai", image_api_key="k")
    tool = ImageTool(workspaces, db_factory, settings, max_file_size=10_000_000, max_width=2048, max_height=2048,
                      max_count=4, max_file_size_mb=10)
    task = PlannedTask(id="t1", kind="image_generate", title="Robot logo")
    result = await tool.run(ToolContext(project_id=project.id, conversation_id=uuid.uuid4(), task=task,
                                         provider=make_claude(lambda r: tool_use(SPEC, name="submit_image_specification"))))
    assert result.status == "succeeded", result.message
    return {"project_id": str(project.id), "image_id": result.data["image_id"], "filename": result.data["filenames"][0]}


async def test_list_and_get_image(client, image):
    listed = (await client.get(f"/api/projects/{image['project_id']}/images")).json()
    assert len(listed) == 1 and listed[0]["width"] == 512 and listed[0]["format"] == "png"

    got = (await client.get(f"/api/projects/{image['project_id']}/images/{image['image_id']}")).json()
    assert got["status"] == "ready" and got["operation"] == "generate" and got["version"] == 1


async def test_get_image_404_for_wrong_project(client, image):
    other = await new_project(client)
    assert (await client.get(f"/api/projects/{other}/images/{image['image_id']}")).status_code == 404


async def test_images_endpoint_404_for_unknown_project(client):
    assert (await client.get(f"/api/projects/{uuid.uuid4()}/images")).status_code == 404


async def test_validate_endpoint_reports_a_healthy_image(client, image):
    result = (await client.post(f"/api/projects/{image['project_id']}/images/{image['image_id']}/validate")).json()
    assert result[image["filename"]]["valid"] is True


async def test_validate_endpoint_detects_a_corrupted_file(client, image, tmp_path):
    for path in tmp_path.rglob("*.png"):
        path.write_bytes(b"corrupted")
    result = (await client.post(f"/api/projects/{image['project_id']}/images/{image['image_id']}/validate")).json()
    assert result[image["filename"]]["valid"] is False


async def test_edit_endpoint_updates_version_and_keeps_both_files(client, image):
    updated = {**SPEC, "operation": "edit", "prompt": "Remove the background"}
    app.dependency_overrides[get_provider] = lambda: make_claude(
        lambda r: tool_use({"summary": "s", "specification": updated}, name="submit_image_edit"))
    r = await client.post(f"/api/projects/{image['project_id']}/images/{image['image_id']}/edit",
                           json={"instruction": "Remove the background"})
    body = r.json()
    assert r.status_code == 200 and body["version"] == 2 and body["operation"] == "edit"
    assert len(body["files"]) == 2  # original + edited, versioned not overwritten


async def test_edit_endpoint_rejects_an_empty_instruction(client, image):
    app.dependency_overrides[get_provider] = lambda: make_claude(lambda r: tool_use(SPEC, name="submit_image_edit"))
    r = await client.post(f"/api/projects/{image['project_id']}/images/{image['image_id']}/edit", json={"instruction": ""})
    assert r.status_code == 422


async def test_export_downloads_the_real_image_bytes(client, image):
    r = await client.get(f"/api/projects/{image['project_id']}/images/{image['image_id']}/export")
    assert r.status_code == 200 and r.headers["content-type"] == "image/png"
    Image.open(io.BytesIO(r.content)).verify()


async def test_export_specific_variant_by_filename(client, image):
    r = await client.get(f"/api/projects/{image['project_id']}/images/{image['image_id']}/export/{image['filename']}")
    assert r.status_code == 200


async def test_export_variant_rejects_a_filename_not_belonging_to_this_asset(client, image):
    r = await client.get(f"/api/projects/{image['project_id']}/images/{image['image_id']}/export/not-mine.png")
    assert r.status_code == 404


async def test_export_variant_rejects_path_traversal(client, image):
    r = await client.get(f"/api/projects/{image['project_id']}/images/{image['image_id']}/export/..%2F..%2Fetc%2Fpasswd")
    assert r.status_code in (400, 404)


async def test_export_does_not_expose_filesystem_paths(client, image, tmp_path):
    r = await client.get(f"/api/projects/{image['project_id']}/images/{image['image_id']}")
    assert str(tmp_path) not in r.text and "storage" not in r.text.lower()
