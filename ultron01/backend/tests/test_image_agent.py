import io
import json
import uuid

import httpx
import pytest
from PIL import Image

from app.agents.image_agent import ImageAgent, ImageAgentError
from app.schemas.image import ImageSpecification
from app.services.image_provider import GeneratedImage, ImageProvider
from app.services.workspace import WorkspaceManager
from tests.helpers import make_claude, tool_use

SPEC = {
    "prompt": "A futuristic robot logo", "negative_prompt": None, "operation": "generate", "style": None,
    "width": 512, "height": 512, "number_of_images": 1, "output_format": "png", "input_image": None,
    "output_filename": None,
}


def real_png(size=(512, 512)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, color=(10, 20, 30)).save(buf, format="PNG")
    return buf.getvalue()


def ws(tmp_path):
    return WorkspaceManager(tmp_path, max_files=20, max_file_size=10_000_000).create(uuid.uuid4(), category="images")


class FakeImageProvider(ImageProvider):
    name = "fake"

    def __init__(self, images=None, supports_variation=False):
        self._images = images if images is not None else [GeneratedImage(data=real_png(), format="png")]
        self._supports_variation = supports_variation
        self.generate_calls = []
        self.edit_calls = []

    async def generate(self, spec):
        self.generate_calls.append(spec)
        return self._images

    async def edit(self, spec, input_bytes):
        self.edit_calls.append((spec, input_bytes))
        return self._images

    async def variation(self, spec, input_bytes):
        if not self._supports_variation:
            return await super().variation(spec, input_bytes)
        return self._images


def agent(llm_handler, image_provider=None, **limits):
    defaults = dict(max_width=2048, max_height=2048, max_count=4, max_file_size_mb=10)
    defaults.update(limits)
    return ImageAgent(make_claude(llm_handler), image_provider or FakeImageProvider(), **defaults)


async def test_derive_specification_uses_forced_tool_and_clamps_to_limits():
    def handler(req):
        body = json.loads(req.content)
        assert body["tool_choice"] == {"type": "tool", "name": "submit_image_specification"}
        return tool_use({**SPEC, "width": 4000, "height": 4000, "number_of_images": 99}, name="submit_image_specification")

    a = agent(handler, max_width=1024, max_height=1024, max_count=4)
    spec = await a.derive_specification(title="robot logo", requirements=["futuristic"], parameters={})
    assert spec.width == 1024 and spec.height == 1024 and spec.number_of_images == 4  # clamped, not rejected


async def test_generate_and_validate_writes_a_real_image(tmp_path):
    provider = FakeImageProvider()
    a = agent(lambda r: httpx.Response(200), provider)
    workspace = ws(tmp_path)
    filenames, v = await a.generate_and_validate(ImageSpecification.model_validate(SPEC), workspace)
    assert v.valid and len(filenames) == 1 and filenames[0].endswith(".png")
    assert workspace.resolve(filenames[0]).read_bytes() == provider._images[0].data


async def test_multiple_images_get_distinct_numbered_filenames(tmp_path):
    provider = FakeImageProvider(images=[GeneratedImage(data=real_png(), format="png") for _ in range(3)])
    a = agent(lambda r: httpx.Response(200), provider)
    filenames, v = await a.generate_and_validate(ImageSpecification.model_validate({**SPEC, "number_of_images": 3}), ws(tmp_path))
    assert v.valid and filenames == ["a-futuristic-robot-logo-1.png", "a-futuristic-robot-logo-2.png", "a-futuristic-robot-logo-3.png"]


async def test_invalid_image_from_provider_is_rejected_not_silently_accepted(tmp_path):
    provider = FakeImageProvider(images=[GeneratedImage(data=b"not a real image", format="png")])
    a = agent(lambda r: httpx.Response(200), provider)
    filenames, v = await a.generate_and_validate(ImageSpecification.model_validate(SPEC), ws(tmp_path))
    assert not v.valid and filenames == []


async def test_edit_requires_input_bytes(tmp_path):
    a = agent(lambda r: httpx.Response(200))
    with pytest.raises(ImageAgentError) as exc_info:
        await a.generate_and_validate(ImageSpecification.model_validate({**SPEC, "operation": "edit"}), ws(tmp_path))
    assert exc_info.value.code == "MISSING_INPUT_IMAGE"


async def test_edit_passes_input_bytes_to_provider(tmp_path):
    provider = FakeImageProvider()
    a = agent(lambda r: httpx.Response(200), provider)
    await a.generate_and_validate(ImageSpecification.model_validate({**SPEC, "operation": "edit"}), ws(tmp_path), input_bytes=b"original")
    assert provider.edit_calls[0][1] == b"original"


async def test_variation_unsupported_by_provider_is_reported_honestly(tmp_path):
    a = agent(lambda r: httpx.Response(200), FakeImageProvider(supports_variation=False))
    with pytest.raises(ImageAgentError) as exc_info:
        await a.generate_and_validate(ImageSpecification.model_validate({**SPEC, "operation": "variation"}), ws(tmp_path), input_bytes=b"x")
    assert exc_info.value.code == "OPERATION_NOT_SUPPORTED"


async def test_variation_supported_by_provider_succeeds(tmp_path):
    a = agent(lambda r: httpx.Response(200), FakeImageProvider(supports_variation=True))
    filenames, v = await a.generate_and_validate(ImageSpecification.model_validate({**SPEC, "operation": "variation"}), ws(tmp_path), input_bytes=b"x")
    assert v.valid and filenames


async def test_provider_auth_failure_is_wrapped_as_agent_error(tmp_path):
    class FailingProvider(FakeImageProvider):
        async def generate(self, spec):
            from app.providers.base import ProviderError

            raise ProviderError("IMAGE_PROVIDER_AUTH", "bad credentials")

    a = agent(lambda r: httpx.Response(200), FailingProvider())
    with pytest.raises(ImageAgentError) as exc_info:
        await a.generate_and_validate(ImageSpecification.model_validate(SPEC), ws(tmp_path))
    assert exc_info.value.code == "IMAGE_PROVIDER_AUTH"


async def test_edit_llm_step_uses_forced_tool_and_clamps_limits():
    updated = {**SPEC, "prompt": "Make it more minimal", "width": 9999, "number_of_images": 50}

    def handler(req):
        body = json.loads(req.content)
        assert body["tool_choice"] == {"type": "tool", "name": "submit_image_edit"}
        return tool_use({"summary": "s", "specification": updated}, name="submit_image_edit")

    a = agent(handler, max_width=1024, max_count=4)
    new_spec = await a.edit("make it more minimal", ImageSpecification.model_validate(SPEC))
    assert new_spec.prompt == "Make it more minimal" and new_spec.width == 1024 and new_spec.number_of_images == 4


async def test_edit_llm_step_wraps_provider_failure():
    a = agent(lambda r: httpx.Response(401, json={"error": {}}))
    with pytest.raises(ImageAgentError) as exc_info:
        await a.edit("do something", ImageSpecification.model_validate(SPEC))
    assert exc_info.value.code == "EDIT_FAILED"
