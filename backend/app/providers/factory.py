from __future__ import annotations

import httpx

from app.core.config import Settings
from app.providers.anthropic import AnthropicProvider
from app.providers.base import LLMProvider, ProviderError
from app.providers.openai_compat import OpenAICompatibleProvider

# name -> (default base URL, max-tokens parameter name, API key required)
_COMPAT = {
    "openai": ("https://api.openai.com/v1", "max_completion_tokens", True),
    "groq": ("https://api.groq.com/openai/v1", "max_tokens", True),
    "ollama": ("http://localhost:11434/v1", "max_tokens", False),
}
_DEFAULT_MODELS = {"claude": "claude-sonnet-5"}
_ALIASES = {"anthropic": "claude"}
SUPPORTED = ("claude", *_COMPAT)


def _not_configured(message: str) -> ProviderError:
    return ProviderError("PROVIDER_NOT_CONFIGURED", message, status_code=503)


def build_provider(settings: Settings, transport: httpx.AsyncBaseTransport | None = None) -> LLMProvider:
    name = settings.llm_provider.strip().lower()
    name = _ALIASES.get(name, name)
    if not name:
        raise _not_configured("No AI provider is configured. Set LLM_PROVIDER on the server.")
    if name not in SUPPORTED:
        raise _not_configured(f"Unknown LLM_PROVIDER '{name}'. Supported: {', '.join(SUPPORTED)}.")

    model = settings.llm_model.strip() or _DEFAULT_MODELS.get(name, "")
    if not model:
        raise _not_configured("LLM_MODEL is required for this provider.")

    common = dict(
        api_key=settings.llm_api_key,
        model=model,
        timeout=settings.llm_timeout_seconds,
        max_retries=settings.llm_max_retries,
        max_tokens=settings.llm_max_tokens,
        transport=transport,
    )
    if name == "claude":
        if not settings.llm_api_key:
            raise _not_configured("LLM_API_KEY is required for Claude.")
        return AnthropicProvider(base_url=settings.llm_base_url or "https://api.anthropic.com", **common)

    base_url, token_param, needs_key = _COMPAT[name]
    if needs_key and not settings.llm_api_key:
        raise _not_configured(f"LLM_API_KEY is required for {name}.")
    return OpenAICompatibleProvider(
        provider_name=name, max_tokens_param=token_param, base_url=settings.llm_base_url or base_url, **common
    )
