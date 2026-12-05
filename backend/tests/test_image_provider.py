import base64
import json

import httpx
import pytest

from app.core.config import Settings
from app.providers.base import ProviderError
from app.schemas.image import ImageSpecification
from app.services.image_provider import NotSupportedError, OpenAIImageProvider, build_image_provider

FAKE_PNG = base64.b64encode(b"\x89PNG\r\n\x1a\nfake-but-plausible-bytes").decode()


def spec(**over):
    base = {"prompt": "A futuristic robot logo", "width": 512, "height": 512, "number_of_images": 1}
    base.update(over)
    return ImageSpecification.model_validate(base)


def provider(handler, **kw):
    return OpenAIImageProvider(api_key="test-key", model="test-model", max_retries=kw.pop("max_retries", 2),
                                backoff_base=0, transport=httpx.MockTransport(handler), **kw)


def image_response(n=1):
    return httpx.Response(200, json={"data": [{"b64_json": FAKE_PNG} for _ in range(n)]})


async def test_generate_sends_correct_request_and_decodes_images():
    seen = {}

    def handler(req: httpx.Request):
        seen["path"] = req.url.path
        seen["auth"] = req.headers.get("authorization")
        seen["body"] = json.loads(req.content)
        return image_response(2)

    images = await provider(handler).generate(spec(number_of_images=2))
    # The real OpenAI endpoint is https://api.openai.com/v1/images/generations. base_url="https://api.openai.com/v1"
    # + relative path "/images/generations" correctly resolves to "/v1/images/generations" - this was the
    # actual, correct resolved path all along; the original assertion here predicted the wrong one.
    assert seen["path"] == "/v1/images/generations" and seen["auth"] == "Bearer test-key"
    assert seen["body"] == {"model": "test-model", "prompt": "A futuristic robot logo", "n": 2,
                             "size": "512x512", "response_format": "b64_json"}
    assert len(images) == 2 and images[0].data == base64.b64decode(FAKE_PNG) and images[0].format == "png"


async def test_edit_sends_multipart_request_with_image_and_prompt():
    seen = {}

    def handler(req: httpx.Request):
        seen["path"] = req.url.path
        seen["content_type"] = req.headers.get("content-type", "")
        return image_response(1)

    images = await provider(handler).edit(spec(operation="edit"), b"original-image-bytes")
    assert seen["path"] == "/v1/images/edits" and "multipart/form-data" in seen["content_type"]
    assert len(images) == 1


async def test_variation_is_not_supported_by_default():
    p = provider(lambda r: httpx.Response(200))
    with pytest.raises(NotSupportedError) as exc_info:
        await p.variation(spec(operation="variation"), b"bytes")
    assert exc_info.value.code == "OPERATION_NOT_SUPPORTED" and not exc_info.value.retryable


async def test_auth_error_is_not_retried_and_key_not_leaked():
    calls = []

    def handler(req):
        calls.append(1)
        return httpx.Response(401, json={"error": {"message": "bad key test-key"}})

    with pytest.raises(ProviderError) as exc_info:
        await provider(handler).generate(spec())
    assert exc_info.value.code == "IMAGE_PROVIDER_AUTH" and not exc_info.value.retryable and len(calls) == 1
    assert "test-key" not in exc_info.value.message


async def test_rate_limit_is_retried_then_succeeds():
    calls = []

    def handler(req):
        calls.append(1)
        return httpx.Response(429) if len(calls) == 1 else image_response(1)

    images = await provider(handler).generate(spec())
    assert len(images) == 1 and len(calls) == 2


async def test_server_error_exhausts_retries():
    calls = []

    def handler(req):
        calls.append(1)
        return httpx.Response(503)

    with pytest.raises(ProviderError) as exc_info:
        await provider(handler).generate(spec())
    assert exc_info.value.code == "IMAGE_PROVIDER_UNAVAILABLE" and len(calls) == 3


async def test_timeout_maps_to_timeout_error():
    def handler(req):
        raise httpx.ReadTimeout("slow", request=req)

    with pytest.raises(ProviderError) as exc_info:
        await provider(handler, max_retries=0).generate(spec())
    assert exc_info.value.code == "IMAGE_PROVIDER_TIMEOUT" and exc_info.value.status_code == 504


async def test_empty_data_array_is_an_invalid_response():
    p = provider(lambda r: httpx.Response(200, json={"data": []}))
    with pytest.raises(ProviderError) as exc_info:
        await p.generate(spec())
    assert exc_info.value.code == "IMAGE_PROVIDER_INVALID_RESPONSE"


async def test_missing_b64_json_is_an_invalid_response():
    p = provider(lambda r: httpx.Response(200, json={"data": [{"url": "https://example.com/x.png"}]}))
    with pytest.raises(ProviderError) as exc_info:
        await p.generate(spec())
    assert exc_info.value.code == "IMAGE_PROVIDER_INVALID_RESPONSE"


def S(**kw):
    return Settings(_env_file=None, **kw)


def test_build_image_provider_requires_provider_name():
    with pytest.raises(ProviderError) as exc_info:
        build_image_provider(S())
    assert exc_info.value.code == "IMAGE_PROVIDER_NOT_CONFIGURED" and exc_info.value.status_code == 503


def test_build_image_provider_rejects_unknown_provider():
    with pytest.raises(ProviderError) as exc_info:
        build_image_provider(S(image_provider="stability", image_api_key="k"))
    assert exc_info.value.code == "IMAGE_PROVIDER_NOT_CONFIGURED"


def test_build_image_provider_requires_api_key():
    with pytest.raises(ProviderError):
        build_image_provider(S(image_provider="openai"))


def test_build_image_provider_succeeds_with_defaults():
    p = build_image_provider(S(image_provider="openai", image_api_key="k"))
    assert isinstance(p, OpenAIImageProvider) and p.model == "gpt-image-1"


def test_build_image_provider_respects_explicit_model_and_base_url():
    p = build_image_provider(S(image_provider="openai", image_api_key="k", image_model="dall-e-3",
                                image_base_url="https://proxy.example/v1"))
    assert p.model == "dall-e-3" and p._client.base_url.host == "proxy.example"
