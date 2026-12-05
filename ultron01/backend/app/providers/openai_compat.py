import json
from typing import Any

from app.providers.base import ChatMessage, HTTPProvider, ProviderError


class OpenAICompatibleProvider(HTTPProvider):
    """Chat Completions API. Serves OpenAI, Groq and Ollama, which share this wire format."""

    path = "/chat/completions"

    def __init__(self, *, provider_name: str, max_tokens_param: str = "max_tokens", **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.name = provider_name
        self._max_tokens_param = max_tokens_param

    def _headers(self) -> dict[str, str]:
        headers = {"content-type": "application/json"}
        if self.api_key:
            headers["authorization"] = f"Bearer {self.api_key}"
        return headers

    def _build_payload(self, system, messages, max_tokens, stream):
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, *({"role": m.role, "content": m.content} for m in messages)],
            self._max_tokens_param: max_tokens or self.max_tokens,
        }
        if stream:
            payload["stream"] = True
        return payload

    @staticmethod
    def _message(data: dict[str, Any]) -> dict[str, Any]:
        try:
            return data["choices"][0]["message"]
        except (KeyError, IndexError, TypeError):
            raise ProviderError("PROVIDER_INVALID_RESPONSE", "The AI provider returned an unexpected response.") from None

    def _extract_text(self, data):
        text = self._message(data).get("content") or ""
        if not text:
            raise ProviderError("PROVIDER_INVALID_RESPONSE", "The AI provider returned an empty response.")
        return text

    def _parse_stream_line(self, line):
        if not line.startswith("data:"):
            return None
        body = line[5:].strip()
        if not body or body == "[DONE]":
            return None
        try:
            choices = json.loads(body).get("choices") or []
            return (choices[0].get("delta") or {}).get("content") if choices else None
        except (ValueError, AttributeError):
            return None

    async def _structured_raw(self, *, system, messages, json_schema, name, description):
        payload = self._build_payload(system, messages, None, False)
        payload["tools"] = [{"type": "function", "function": {"name": name, "description": description, "parameters": json_schema}}]
        payload["tool_choice"] = {"type": "function", "function": {"name": name}}
        message = self._message(await self._post(payload))
        calls = message.get("tool_calls") or []
        candidate = calls[0].get("function", {}).get("arguments") if calls else message.get("content")
        try:
            parsed = json.loads(candidate) if isinstance(candidate, str) else candidate
        except ValueError:
            parsed = None
        if not isinstance(parsed, dict):
            raise ProviderError("PROVIDER_INVALID_RESPONSE", "The AI did not return structured output.", retryable=True)
        return parsed
