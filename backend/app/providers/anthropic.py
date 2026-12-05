import json
from typing import Any

from app.providers.base import ChatMessage, HTTPProvider, ProviderError


class AnthropicProvider(HTTPProvider):
    """Claude via the Anthropic Messages API (plain HTTP; no SDK dependency)."""

    name = "claude"
    path = "/v1/messages"

    def _headers(self) -> dict[str, str]:
        return {"x-api-key": self.api_key, "anthropic-version": "2023-06-01", "content-type": "application/json"}

    def _build_payload(self, system, messages, max_tokens, stream):
        payload: dict[str, Any] = {
            "model": self.model,
            "max_tokens": max_tokens or self.max_tokens,
            "system": system,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
        }
        if stream:
            payload["stream"] = True
        return payload

    def _extract_text(self, data):
        blocks = data.get("content") or []
        text = "".join(b.get("text", "") for b in blocks if isinstance(b, dict) and b.get("type") == "text")
        if not text:
            raise ProviderError("PROVIDER_INVALID_RESPONSE", "The AI provider returned an empty response.")
        return text

    def _parse_stream_line(self, line):
        if not line.startswith("data:"):
            return None
        try:
            event = json.loads(line[5:].strip())
        except ValueError:
            return None
        kind = event.get("type")
        if kind == "error":
            raise ProviderError("PROVIDER_UNAVAILABLE", "The AI provider reported an error mid-response.", retryable=True)
        if kind == "content_block_delta":
            delta = event.get("delta") or {}
            if delta.get("type") == "text_delta":
                return delta.get("text")
        return None

    async def _structured_raw(self, *, system, messages, json_schema, name, description):
        payload = self._build_payload(system, messages, None, False)
        payload["tools"] = [{"name": name, "description": description, "input_schema": json_schema}]
        payload["tool_choice"] = {"type": "tool", "name": name}
        data = await self._post(payload)
        for block in data.get("content") or []:
            if isinstance(block, dict) and block.get("type") == "tool_use" and block.get("name") == name:
                if isinstance(block.get("input"), dict):
                    return block["input"]
        raise ProviderError("PROVIDER_INVALID_RESPONSE", "The AI did not return structured output.", retryable=True)
