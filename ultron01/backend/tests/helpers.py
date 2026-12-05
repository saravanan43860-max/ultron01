import json

import httpx

from app.providers.anthropic import AnthropicProvider

VALID_ANALYSIS = {
    "intent": "create",
    "summary": "Build a clothing shop website.",
    "tasks": [
        {
            "id": "t1", "kind": "website", "title": "Clothing shop website",
            "requirements": ["black and orange theme"], "parameters": {"pages": 4}, "depends_on": [],
        }
    ],
    "needs_clarification": False,
    "clarification_question": None,
    "project_type_hint": "website",
}


def claude_sse(*chunks: str) -> bytes:
    events = [{"type": "message_start"}, {"type": "content_block_start", "index": 0}]
    events += [{"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": c}} for c in chunks]
    events += [{"type": "message_stop"}]
    return b"".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n".encode() for e in events)


def make_claude(handler, **kw) -> AnthropicProvider:
    """Real AnthropicProvider wired to a simulated HTTP endpoint (no network)."""
    return AnthropicProvider(
        api_key="test-key", model="test-model", base_url="https://api.anthropic.com",
        max_retries=kw.pop("max_retries", 2), backoff_base=0, transport=httpx.MockTransport(handler), **kw,
    )


def tool_use(payload: dict, name: str = "submit_analysis") -> httpx.Response:
    return httpx.Response(200, json={"content": [{"type": "tool_use", "name": name, "input": payload}]})


def parse_sse(text: str) -> list[tuple[str, dict]]:
    out = []
    for block in text.strip().split("\n\n"):
        head, data = block.split("\n", 1)
        out.append((head.removeprefix("event: "), json.loads(data.removeprefix("data: "))))
    return out
