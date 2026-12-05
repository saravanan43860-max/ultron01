"""LLM provider abstraction: one interface, many backends."""
from __future__ import annotations

import asyncio
import json
import logging
from abc import ABC, abstractmethod
from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Any, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

log = logging.getLogger("ultron.provider")
T = TypeVar("T", bound=BaseModel)


@dataclass(frozen=True)
class ChatMessage:
    role: str  # "user" | "assistant"
    content: str


class ProviderError(Exception):
    """Normalised provider failure. `message` is always safe to show to end users."""

    def __init__(self, code: str, message: str, *, retryable: bool = False, status_code: int = 502) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.retryable = retryable
        self.status_code = status_code


def inline_refs(schema: dict[str, Any]) -> dict[str, Any]:
    """Resolve $ref/$defs so every provider receives a self-contained JSON schema."""
    defs = schema.get("$defs", {})

    def walk(node: Any) -> Any:
        if isinstance(node, dict):
            if "$ref" in node:
                resolved = walk(defs[node["$ref"].rsplit("/", 1)[-1]])
                extra = {k: walk(v) for k, v in node.items() if k != "$ref"}
                return {**resolved, **extra}
            return {k: walk(v) for k, v in node.items() if k != "$defs"}
        if isinstance(node, list):
            return [walk(v) for v in node]
        return node

    return walk(schema)


def error_for_status(status: int) -> ProviderError:
    if status in (401, 403):
        return ProviderError("PROVIDER_AUTH", "The AI provider rejected the server's credentials.", status_code=502)
    if status == 429:
        return ProviderError("PROVIDER_RATE_LIMITED", "The AI provider is rate limiting requests. Try again shortly.", retryable=True, status_code=429)
    if status >= 500:
        return ProviderError("PROVIDER_UNAVAILABLE", "The AI provider is temporarily unavailable.", retryable=True)
    return ProviderError("PROVIDER_BAD_REQUEST", "The AI provider rejected the request.", status_code=502)


class LLMProvider(ABC):
    name: str
    model: str

    @abstractmethod
    async def complete(self, *, system: str, messages: list[ChatMessage], max_tokens: int | None = None) -> str: ...

    @abstractmethod
    def stream(self, *, system: str, messages: list[ChatMessage], max_tokens: int | None = None) -> AsyncIterator[str]: ...

    @abstractmethod
    async def _structured_raw(
        self, *, system: str, messages: list[ChatMessage], json_schema: dict[str, Any], name: str, description: str
    ) -> dict[str, Any]: ...

    async def structured(
        self,
        *,
        system: str,
        messages: list[ChatMessage],
        schema: type[T],
        name: str = "submit_result",
        description: str = "Submit the structured result.",
        max_attempts: int = 2,
    ) -> T:
        """Get a validated Pydantic object. On invalid output, feed the errors back once and retry."""
        json_schema = inline_refs(schema.model_json_schema())
        msgs = list(messages)
        for attempt in range(max_attempts):
            raw = await self._structured_raw(
                system=system, messages=msgs, json_schema=json_schema, name=name, description=description
            )
            try:
                return schema.model_validate(raw)
            except ValidationError as exc:
                problems = "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors()[:5])
                log.warning("Structured output invalid (attempt %d): %s", attempt + 1, problems)
                msgs = msgs + [
                    ChatMessage("assistant", json.dumps(raw)),
                    ChatMessage("user", f"That result failed validation ({problems}). Submit a corrected result."),
                ]
        raise ProviderError(
            "STRUCTURED_OUTPUT_INVALID", "The AI returned a response ULTRON_01 could not understand.", retryable=True
        )

    async def aclose(self) -> None:
        return None


class HTTPProvider(LLMProvider):
    """Shared HTTP plumbing: timeouts, retries with backoff, error normalisation, SSE streaming."""

    path: str

    def __init__(
        self,
        *,
        api_key: str,
        model: str,
        base_url: str,
        timeout: float = 60.0,
        max_retries: int = 2,
        max_tokens: int = 4096,
        backoff_base: float = 0.5,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.api_key = api_key
        self.model = model
        self.max_tokens = max_tokens
        self.max_retries = max_retries
        self.backoff_base = backoff_base
        self._client = httpx.AsyncClient(
            base_url=base_url, timeout=httpx.Timeout(timeout, connect=10.0), transport=transport
        )

    # ---- provider-specific hooks
    @abstractmethod
    def _headers(self) -> dict[str, str]: ...

    @abstractmethod
    def _build_payload(self, system: str, messages: list[ChatMessage], max_tokens: int | None, stream: bool) -> dict[str, Any]: ...

    @abstractmethod
    def _extract_text(self, data: dict[str, Any]) -> str: ...

    @abstractmethod
    def _parse_stream_line(self, line: str) -> str | None: ...

    # ---- shared behaviour
    @staticmethod
    def _transport_error(exc: Exception) -> ProviderError:
        if isinstance(exc, httpx.TimeoutException):
            return ProviderError("PROVIDER_TIMEOUT", "The AI provider took too long to respond.", retryable=True, status_code=504)
        return ProviderError("PROVIDER_UNAVAILABLE", "Could not reach the AI provider.", retryable=True)

    async def _post(self, payload: dict[str, Any]) -> dict[str, Any]:
        attempt = 0
        while True:
            try:
                resp = await self._client.post(self.path, json=payload, headers=self._headers())
                if resp.status_code >= 400:
                    log.warning("Provider %s returned HTTP %d", self.name, resp.status_code)
                    raise error_for_status(resp.status_code)
                try:
                    return resp.json()
                except ValueError:
                    raise ProviderError("PROVIDER_INVALID_RESPONSE", "The AI provider returned an unreadable response.")
            except ProviderError as exc:
                err = exc
            except httpx.HTTPError as exc:
                err = self._transport_error(exc)
            if not err.retryable or attempt >= self.max_retries:
                raise err
            await asyncio.sleep(self.backoff_base * (2**attempt))
            attempt += 1

    async def complete(self, *, system: str, messages: list[ChatMessage], max_tokens: int | None = None) -> str:
        return self._extract_text(await self._post(self._build_payload(system, messages, max_tokens, False)))

    async def stream(self, *, system: str, messages: list[ChatMessage], max_tokens: int | None = None) -> AsyncIterator[str]:
        payload = self._build_payload(system, messages, max_tokens, True)
        try:
            async with self._client.stream("POST", self.path, json=payload, headers=self._headers()) as resp:
                if resp.status_code >= 400:
                    await resp.aread()
                    log.warning("Provider %s returned HTTP %d", self.name, resp.status_code)
                    raise error_for_status(resp.status_code)
                async for line in resp.aiter_lines():
                    text = self._parse_stream_line(line)
                    if text:
                        yield text
        except ProviderError:
            raise
        except httpx.HTTPError as exc:
            raise self._transport_error(exc) from exc

    async def aclose(self) -> None:
        await self._client.aclose()
