import pytest

from app.core.config import Settings
from app.providers import ProviderError, build_provider
from app.providers.anthropic import AnthropicProvider
from app.providers.openai_compat import OpenAICompatibleProvider


def S(**kw):
    return Settings(_env_file=None, **kw)


def test_claude_default_model_and_alias():
    p = build_provider(S(llm_provider=" Anthropic ", llm_api_key="k"))
    assert isinstance(p, AnthropicProvider) and p.name == "claude" and p.model == "claude-sonnet-5"


@pytest.mark.parametrize(
    "kw",
    [
        {},  # nothing configured
        {"llm_provider": "nope", "llm_api_key": "k"},  # unknown
        {"llm_provider": "claude"},  # missing key
        {"llm_provider": "openai", "llm_api_key": "k"},  # missing model
        {"llm_provider": "groq", "llm_model": "m"},  # missing key
    ],
)
def test_misconfiguration_raises_not_configured(kw):
    with pytest.raises(ProviderError) as e:
        build_provider(S(**kw))
    assert e.value.code == "PROVIDER_NOT_CONFIGURED" and e.value.status_code == 503


def test_ollama_without_key_and_base_url_override():
    p = build_provider(S(llm_provider="ollama", llm_model="m", llm_base_url="http://gpu-box:11434/v1"))
    assert isinstance(p, OpenAICompatibleProvider) and p._client.base_url.host == "gpu-box"


def test_llm_configured_flag():
    assert not S().llm_configured
    assert S(llm_provider="claude", llm_api_key="k").llm_configured
    assert S(llm_provider="ollama").llm_configured
