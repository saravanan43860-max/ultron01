"""Image provider abstraction, mirroring app/providers (the LLM provider layer): one interface, swappable
backends, no vendor hard-coded into the Image Agent. Reuses ProviderError (app/providers/base.py) so the tool/API
layers catch one consistent provider-failure shape regardless of whether it came from the LLM or an image provider.
"""
from __future__ import annotations

import asyncio
import base64
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass

import httpx

from app.providers.base import ProviderError
from app.schemas.image import ImageSpecification

log = logging.getLogger("ultron.image_provider")


class NotSupportedError(ProviderError):
    """The configured provider does not support the requested operation (e.g. variations). Never faked."""

    def __init__(self, message: str) -> None:
        super().__init__("OPERATION_NOT_SUPPORTED", message, retryable=False, status_code=422)


@dataclass(frozen=True)
class GeneratedImage:
    data: bytes
    format: str


def _error_for_status(status: int) -> ProviderError:
    if status in (401, 403):
        return ProviderError("IMAGE_PROVIDER_AUTH", "The image provider rejected the server's credentials.", status_code=502)
    if status == 429:
        return ProviderError("IMAGE_PROVIDER_RATE_LIMITED", "The image provider is rate limiting requests. Try again shortly.",
                              retryable=True, status_code=429)
    if status >= 500:
        return ProviderError("IMAGE_PROVIDER_UNAVAILABLE", "The image provider is temporarily unavailable.", retryable=True)
    return ProviderError("IMAGE_PROVIDER_BAD_REQUEST", "The image provider rejected the request.", status_code=502)


class ImageProvider(ABC):
    name: str

    @abstractmethod
    async def generate(self, spec: ImageSpecification) -> list[GeneratedImage]: ...

    @abstractmethod
    async def edit(self, spec: ImageSpecification, input_bytes: bytes) -> list[GeneratedImage]: ...

    async def variation(self, spec: ImageSpecification, input_bytes: bytes) -> list[GeneratedImage]:
        raise NotSupportedError(f"{self.name} does not support generating variations of an existing image.")

    async def aclose(self) -> None:
        return None


class OpenAIImageProvider(ImageProvider):
    """Calls OpenAI's Images API directly over HTTP (no SDK dependency), matching the style of AnthropicProvider."""

    name = "openai"

    def __init__(self, *, api_key: str, model: str, base_url: str = "https://api.openai.com/v1",
                 timeout: float = 90.0, max_retries: int = 2, backoff_base: float = 0.5,
                 transport: httpx.AsyncBaseTransport | None = None) -> None:
        self.api_key = api_key
        self.model = model
        self.max_retries = max_retries
        self.backoff_base = backoff_base
        self._client = httpx.AsyncClient(
            base_url=base_url, timeout=httpx.Timeout(timeout, connect=10.0), transport=transport,
            headers={"Authorization": f"Bearer {api_key}"},
        )

    async def _request(self, method: str, path: str, **kwargs) -> dict:
        attempt = 0
        while True:
            try:
                resp = await self._client.request(method, path, **kwargs)
                if resp.status_code >= 400:
                    log.warning("Image provider %s returned HTTP %d", self.name, resp.status_code)
                    raise _error_for_status(resp.status_code)
                try:
                    return resp.json()
                except ValueError:
                    raise ProviderError("IMAGE_PROVIDER_INVALID_RESPONSE", "The image provider returned an unreadable response.")
            except ProviderError as exc:
                err = exc
            except httpx.TimeoutException:
                err = ProviderError("IMAGE_PROVIDER_TIMEOUT", "The image provider took too long to respond.", retryable=True, status_code=504)
            except httpx.HTTPError:
                err = ProviderError("IMAGE_PROVIDER_UNAVAILABLE", "Could not reach the image provider.", retryable=True)
            if not err.retryable or attempt >= self.max_retries:
                raise err
            await asyncio.sleep(self.backoff_base * (2**attempt))
            attempt += 1

    @staticmethod
    def _decode(data: dict, output_format: str) -> list[GeneratedImage]:
        images = data.get("data") or []
        if not images:
            raise ProviderError("IMAGE_PROVIDER_INVALID_RESPONSE", "The image provider returned no images.")
        out = []
        for item in images:
            b64 = item.get("b64_json")
            if not b64:
                raise ProviderError("IMAGE_PROVIDER_INVALID_RESPONSE", "The image provider did not return image data.")
            out.append(GeneratedImage(data=base64.b64decode(b64), format=output_format))
        return out

    async def generate(self, spec: ImageSpecification) -> list[GeneratedImage]:
        payload = {
            "model": self.model, "prompt": spec.prompt, "n": spec.number_of_images,
            "size": f"{spec.width}x{spec.height}", "response_format": "b64_json",
        }
        data = await self._request("POST", "/images/generations", json=payload)
        return self._decode(data, spec.output_format)

    async def edit(self, spec: ImageSpecification, input_bytes: bytes) -> list[GeneratedImage]:
        files = {"image": ("input.png", input_bytes, "image/png")}
        form = {"model": self.model, "prompt": spec.prompt, "n": str(spec.number_of_images),
                "size": f"{spec.width}x{spec.height}", "response_format": "b64_json"}
        data = await self._request("POST", "/images/edits", data=form, files=files)
        return self._decode(data, spec.output_format)

    async def aclose(self) -> None:
        await self._client.aclose()


def build_image_provider(settings, transport: httpx.AsyncBaseTransport | None = None) -> ImageProvider:
    """Mirrors app.providers.factory.build_provider's shape: raises a structured, retryable-false
    PROVIDER_NOT_CONFIGURED error rather than silently returning None, so callers handle one error path."""
    name = settings.image_provider.strip().lower()
    if not name:
        raise ProviderError("IMAGE_PROVIDER_NOT_CONFIGURED", "No image provider is configured. Set IMAGE_PROVIDER on the server.",
                             status_code=503)
    if name != "openai":
        raise ProviderError("IMAGE_PROVIDER_NOT_CONFIGURED", f"Unknown IMAGE_PROVIDER '{name}'. Supported: openai.", status_code=503)
    if not settings.image_api_key:
        raise ProviderError("IMAGE_PROVIDER_NOT_CONFIGURED", "IMAGE_API_KEY is required for the openai image provider.", status_code=503)
    model = settings.image_model.strip() or "gpt-image-1"
    return OpenAIImageProvider(
        api_key=settings.image_api_key, model=model, base_url=settings.image_base_url or "https://api.openai.com/v1",
        timeout=settings.image_timeout_seconds, max_retries=settings.image_max_retries, transport=transport,
    )
