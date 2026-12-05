import json

import httpx
import pytest

from app.core.config import Settings
from app.providers import ChatMessage, ProviderError, build_provider
from app.schemas.understanding import RequestAnalysis
from tests.helpers import VALID_ANALYSIS

MSGS = [ChatMessage("user", "hi")]


def provider(name: str, handler, **env):
    s = Settings(_env_file=None, llm_provider=name, llm_api_key=env.pop("key", "test-key"), llm_model="m", llm_max_retries=0, **env)
    return build_provider(s, transport=httpx.MockTransport(handler))


async def test_openai_request_shape():
    seen = {}

    def handler(req):
        seen.update(path=req.url.path, auth=req.headers.get("authorization"), body=json.loads(req.content))
        return httpx.Response(200, json={"choices": [{"message": {"content": "Hi"}}]})

    assert await provider("openai", handler).complete(system="sys", messages=MSGS, max_tokens=50) == "Hi"
    assert seen["path"] == "/v1/chat/completions" and seen["auth"] == "Bearer test-key"
    assert seen["body"]["messages"][0] == {"role": "system", "content": "sys"}
    assert seen["body"]["max_completion_tokens"] == 50 and "max_tokens" not in seen["body"]


async def test_groq_uses_max_tokens_and_groq_host():
    seen = {}

    def handler(req):
        seen.update(host=req.url.host, body=json.loads(req.content))
        return httpx.Response(200, json={"choices": [{"message": {"content": "x"}}]})

    await provider("groq", handler).complete(system="s", messages=MSGS)
    assert seen["host"] == "api.groq.com" and "max_tokens" in seen["body"]


async def test_ollama_needs_no_key_and_sends_no_auth_header():
    seen = {}

    def handler(req):
        seen.update(auth=req.headers.get("authorization"), host=req.url.host)
        return httpx.Response(200, json={"choices": [{"message": {"content": "x"}}]})

    await provider("ollama", handler, key="").complete(system="s", messages=MSGS)
    assert seen["auth"] is None and seen["host"] == "localhost"


async def test_stream_parses_chunks_and_done():
    lines = [{"choices": [{"delta": {"content": c}}]} for c in ("Hel", "lo")]
    body = "".join(f"data: {json.dumps(x)}\n\n" for x in lines) + "data: [DONE]\n\n"
    p = provider("openai", lambda r: httpx.Response(200, content=body.encode()))
    assert [c async for c in p.stream(system="s", messages=MSGS)] == ["Hel", "lo"]


async def test_structured_via_tool_call():
    def handler(req):
        body = json.loads(req.content)
        assert body["tool_choice"]["function"]["name"] == "submit_analysis"
        call = {"function": {"name": "submit_analysis", "arguments": json.dumps(VALID_ANALYSIS)}}
        return httpx.Response(200, json={"choices": [{"message": {"content": None, "tool_calls": [call]}}]})

    r = await provider("openai", handler).structured(system="s", messages=MSGS, schema=RequestAnalysis, name="submit_analysis")
    assert r.tasks[0].kind == "website"


async def test_structured_falls_back_to_json_content():
    content = json.dumps(VALID_ANALYSIS)
    p = provider("ollama", lambda r: httpx.Response(200, json={"choices": [{"message": {"content": content}}]}), key="")
    assert (await p.structured(system="s", messages=MSGS, schema=RequestAnalysis, name="submit_analysis")).intent == "create"


async def test_malformed_response_is_provider_error():
    p = provider("openai", lambda r: httpx.Response(200, json={"unexpected": True}))
    with pytest.raises(ProviderError) as e:
        await p.complete(system="s", messages=MSGS)
    assert e.value.code == "PROVIDER_INVALID_RESPONSE"
