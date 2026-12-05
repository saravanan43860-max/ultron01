import json

import httpx
import pytest

from app.providers import ChatMessage, ProviderError
from app.schemas.understanding import RequestAnalysis
from tests.helpers import VALID_ANALYSIS, claude_sse, make_claude, tool_use

MSGS = [ChatMessage("user", "hi")]


async def test_complete_sends_correct_request():
    seen = {}

    def handler(req: httpx.Request):
        seen["path"], seen["key"], seen["body"] = req.url.path, req.headers.get("x-api-key"), json.loads(req.content)
        return httpx.Response(200, json={"content": [{"type": "text", "text": "Hello"}]})

    assert await make_claude(handler).complete(system="sys", messages=MSGS) == "Hello"
    assert seen["path"] == "/v1/messages" and seen["key"] == "test-key"
    assert seen["body"]["model"] == "test-model" and seen["body"]["system"] == "sys"
    assert seen["body"]["messages"] == [{"role": "user", "content": "hi"}]


async def test_stream_yields_text_deltas():
    def handler(req):
        assert json.loads(req.content)["stream"] is True
        return httpx.Response(200, content=claude_sse("Hel", "lo"), headers={"content-type": "text/event-stream"})

    chunks = [c async for c in make_claude(handler).stream(system="s", messages=MSGS)]
    assert chunks == ["Hel", "lo"]


async def test_structured_uses_forced_tool_and_inlined_schema():
    def handler(req):
        body = json.loads(req.content)
        assert body["tool_choice"] == {"type": "tool", "name": "submit_analysis"}
        schema = body["tools"][0]["input_schema"]
        assert "$ref" not in json.dumps(schema) and "$defs" not in schema
        return tool_use(VALID_ANALYSIS)

    result = await make_claude(handler).structured(system="s", messages=MSGS, schema=RequestAnalysis, name="submit_analysis")
    assert result.tasks[0].kind == "website" and result.tasks[0].parameters == {"pages": "4"}


async def test_structured_repairs_invalid_output_once():
    calls = []

    def handler(req):
        calls.append(json.loads(req.content))
        return tool_use({**VALID_ANALYSIS, "intent": "chat"}) if len(calls) == 1 else tool_use(VALID_ANALYSIS)

    result = await make_claude(handler).structured(system="s", messages=MSGS, schema=RequestAnalysis, name="submit_analysis")
    assert result.intent == "create" and len(calls) == 2
    assert "failed validation" in calls[1]["messages"][-1]["content"]


async def test_structured_gives_up_after_two_invalid_outputs():
    bad = {**VALID_ANALYSIS, "intent": "chat"}
    with pytest.raises(ProviderError) as e:
        await make_claude(lambda r: tool_use(bad)).structured(system="s", messages=MSGS, schema=RequestAnalysis, name="submit_analysis")
    assert e.value.code == "STRUCTURED_OUTPUT_INVALID" and e.value.retryable


async def test_retries_rate_limit_then_succeeds():
    calls = []

    def handler(req):
        calls.append(1)
        return httpx.Response(429) if len(calls) == 1 else httpx.Response(200, json={"content": [{"type": "text", "text": "ok"}]})

    assert await make_claude(handler).complete(system="s", messages=MSGS) == "ok" and len(calls) == 2


async def test_auth_error_not_retried_and_key_not_leaked():
    calls = []

    def handler(req):
        calls.append(1)
        return httpx.Response(401, json={"error": {"message": "bad key test-key"}})

    with pytest.raises(ProviderError) as e:
        await make_claude(handler).complete(system="s", messages=MSGS)
    assert e.value.code == "PROVIDER_AUTH" and not e.value.retryable and len(calls) == 1
    assert "test-key" not in e.value.message


async def test_server_error_exhausts_retries():
    calls = []

    def handler(req):
        calls.append(1)
        return httpx.Response(503)

    with pytest.raises(ProviderError) as e:
        await make_claude(handler).complete(system="s", messages=MSGS)
    assert e.value.code == "PROVIDER_UNAVAILABLE" and len(calls) == 3


async def test_timeout_maps_to_timeout_error():
    def handler(req):
        raise httpx.ReadTimeout("slow", request=req)

    with pytest.raises(ProviderError) as e:
        await make_claude(handler, max_retries=0).complete(system="s", messages=MSGS)
    assert e.value.code == "PROVIDER_TIMEOUT" and e.value.status_code == 504


async def test_stream_http_error_is_normalised():
    with pytest.raises(ProviderError) as e:
        async for _ in make_claude(lambda r: httpx.Response(500)).stream(system="s", messages=MSGS):
            pass
    assert e.value.code == "PROVIDER_UNAVAILABLE"
