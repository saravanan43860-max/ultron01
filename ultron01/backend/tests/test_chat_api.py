import httpx
import pytest

from app.api import deps
from app.api.deps import get_provider, get_workspace_manager
from app.core.config import get_settings
from app.main import app
from app.services.workspace import WorkspaceManager
from tests.helpers import VALID_ANALYSIS, claude_sse, make_claude, parse_sse, tool_use

# Phase 4: a website task now runs through the REAL WebsiteTool (registered by app.api.deps.get_tool_registry),
# so the fake Claude endpoint below must answer every structured tool it might be asked for, not just submit_analysis.
_DEFAULT_WEBSITE_SPEC = {
    "project_name": "Zenkart", "description": "", "pages": ["Home"], "sections": ["Home"], "features": [],
    "styling_requirements": [], "responsive": True, "accessibility_requirements": [], "dependencies": [],
    "assets": [], "color_preferences": [], "typography": None, "navigation": [], "functionality": [],
    "user_requirements": [], "requested_project_type": None,
}
_DEFAULT_EDIT_PLAN = {"summary": "edit", "files": [{"path": "styles.css", "content": "body{background:navy}"}]}
_DEFAULT_DOCUMENT_SPEC = {
    "title": "ML Notes", "subtitle": None, "description": "", "document_type": "notes", "author": None,
    "language": "en", "page_size": "A4", "orientation": "portrait",
    "sections": [{"heading": "Intro", "level": 1, "paragraphs": ["hello"], "bullets": [], "numbered": [],
                  "table": None, "quote": None, "code": None, "page_break_after": False}],
    "formats": ["pdf"], "output_filename": None,
}
_DEFAULT_DOCUMENT_EDIT_PLAN = {"summary": "edit", "specification": _DEFAULT_DOCUMENT_SPEC}
_DEFAULT_EXCEL_SPEC = {
    "title": "Sales Report", "description": "",
    "sheets": [{"name": "Sales", "headers": ["Month", "Amount"], "rows": [["Jan", "100"], ["Feb", "200"], ["Total", "=SUM(B2:B3)"]],
                "column_widths": {}, "number_formats": {}, "freeze_panes": "A2", "auto_filter": True, "bold_header": True,
                "merged_ranges": [], "table": None, "charts": []}],
    "output_filename": None,
}
_DEFAULT_EXCEL_EDIT_PLAN = {"summary": "edit", "specification": _DEFAULT_EXCEL_SPEC}
_DEFAULT_PPTX_SPEC = {
    "title": "AI Overview", "subtitle": "An introduction", "author": None, "theme": "professional", "language": "en",
    "slides": [
        {"layout": "title", "title": "AI Overview", "subtitle": "An introduction", "body": [], "notes": None,
         "table": None, "chart": None, "diagram_steps": [], "left_column": [], "right_column": [], "quote": None,
         "quote_author": None, "image_path": None},
        {"layout": "title_content", "title": "Key Points", "subtitle": None, "body": ["Point one", "Point two"],
         "notes": None, "table": None, "chart": None, "diagram_steps": [], "left_column": [], "right_column": [],
         "quote": None, "quote_author": None, "image_path": None},
    ],
    "output_filename": None,
}
_DEFAULT_PPTX_EDIT_PLAN = {"summary": "edit", "specification": _DEFAULT_PPTX_SPEC}
_DEFAULT_IMAGE_SPEC = {
    "prompt": "A futuristic robot logo", "negative_prompt": None, "operation": "generate", "style": None,
    "width": 512, "height": 512, "number_of_images": 1, "output_format": "png", "input_image": None,
    "output_filename": None,
}
_DEFAULT_IMAGE_EDIT_PLAN = {"summary": "edit", "specification": _DEFAULT_IMAGE_SPEC}


def _real_png() -> bytes:
    import io

    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (64, 64), color=(7, 8, 9)).save(buf, format="PNG")
    return buf.getvalue()


class _FakeImageProvider:
    """A fake ImageProvider, used in place of a real one so chat-level image tests never touch the network -
    the LLM side is already faked by `wire`; this fakes the separate image-generation HTTP call."""

    name = "fake"

    async def generate(self, spec):
        from app.services.image_provider import GeneratedImage

        return [GeneratedImage(data=_real_png(), format="png") for _ in range(spec.number_of_images)]

    async def edit(self, spec, input_bytes):
        return await self.generate(spec)

    async def aclose(self):
        return None


@pytest.fixture(autouse=True)
def _isolated_website_workspace(tmp_path, monkeypatch):
    """Website/Document/Excel/PowerPoint/Image generation triggered from these chat tests must never write into
    the real repo's storage/ directory, and image generation must never attempt a real provider HTTP call."""
    app.dependency_overrides[get_workspace_manager] = lambda: WorkspaceManager(tmp_path, max_files=60, max_file_size=300_000)
    monkeypatch.setattr("app.tools.image_tool.build_image_provider", lambda settings: _FakeImageProvider())
    yield
    app.dependency_overrides.pop(get_workspace_manager, None)


@pytest.fixture
def wire(client):
    """Full stack (routes, service, DB, real AnthropicProvider) against a simulated Claude HTTP endpoint."""
    state = {"analysis": VALID_ANALYSIS, "website_spec": _DEFAULT_WEBSITE_SPEC, "edit_plan": _DEFAULT_EDIT_PLAN,
             "document_spec": _DEFAULT_DOCUMENT_SPEC, "document_edit_plan": _DEFAULT_DOCUMENT_EDIT_PLAN,
             "excel_spec": _DEFAULT_EXCEL_SPEC, "excel_edit_plan": _DEFAULT_EXCEL_EDIT_PLAN,
             "pptx_spec": _DEFAULT_PPTX_SPEC, "pptx_edit_plan": _DEFAULT_PPTX_EDIT_PLAN,
             "image_spec": _DEFAULT_IMAGE_SPEC, "image_edit_plan": _DEFAULT_IMAGE_EDIT_PLAN,
             "status": None, "calls": []}

    def handler(req: httpx.Request):
        import json

        body = json.loads(req.content)
        state["calls"].append(body)
        if state["status"]:
            return httpx.Response(state["status"], json={"error": {"type": "x"}})
        if "tools" in body:
            requested = body["tools"][0]["name"]
            payload = {"submit_analysis": state["analysis"], "submit_specification": state["website_spec"],
                       "submit_edit": state["edit_plan"], "submit_document_specification": state["document_spec"],
                       "submit_document_edit": state["document_edit_plan"],
                       "submit_excel_specification": state["excel_spec"],
                       "submit_excel_edit": state["excel_edit_plan"],
                       "submit_pptx_specification": state["pptx_spec"],
                       "submit_pptx_edit": state["pptx_edit_plan"], "submit_image_specification": state["image_spec"],
                       "submit_image_edit": state["image_edit_plan"]}.get(requested, state["analysis"])
            return tool_use(payload, name=requested)
        return httpx.Response(200, content=claude_sse("I understood ", "your request."), headers={"content-type": "text/event-stream"})

    app.dependency_overrides[get_provider] = lambda: make_claude(handler)
    return state


async def new_project(client) -> str:
    return (await client.post("/api/projects", json={"name": "Zenkart"})).json()["id"]


async def test_chat_returns_analysis_reply_and_persists(client, wire):
    pid = await new_project(client)
    r = await client.post("/api/chat", json={"project_id": pid, "message": "Create a website for my clothing shop."})
    assert r.status_code == 200
    body = r.json()
    assert body["analysis"]["tasks"][0]["kind"] == "website"
    assert body["message"]["content"] == "I understood your request."
    assert body["message"]["meta"]["analysis"]["intent"] == "create"

    msgs = (await client.get(f"/api/conversations/{body['conversation_id']}/messages")).json()
    assert [m["role"] for m in msgs] == ["user", "assistant"]
    convs = (await client.get(f"/api/projects/{pid}/conversations")).json()
    assert len(convs) == 1 and convs[0]["title"].startswith("Create a website")


async def test_conversation_history_is_sent_on_followup(client, wire):
    pid = await new_project(client)
    first = (await client.post("/api/chat", json={"project_id": pid, "message": "Create a website."})).json()
    await client.post("/api/chat", json={"project_id": pid, "conversation_id": first["conversation_id"], "message": "Make it blue."})
    # PHASE 4 NOTE: a "Create a website" turn now makes TWO structured calls with a "tools" key —
    # submit_analysis, then WebsiteTool's own submit_specification. Select the analysis call by name
    # so this keeps checking what it always checked, rather than whichever call happened last.
    analysis_calls = [c for c in wire["calls"] if "tools" in c and c["tools"][0]["name"] == "submit_analysis"]
    assert [m["role"] for m in analysis_calls[-1]["messages"]] == ["user", "assistant", "user"]


async def test_stream_event_order_and_persistence(client, wire):
    pid = await new_project(client)
    r = await client.post("/api/chat/stream", json={"project_id": pid, "message": "Create a website."})
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/event-stream")
    events = parse_sse(r.text)
    assert [e for e, _ in events] == [
        "conversation", "status", "analysis", "status", "status",
        "plan", "task_started", "task_finished", "run_completed",
        "status", "token", "token", "done",
    ]
    assert [d["message"] for e, d in events if e == "status"] == [
        "Understanding request...", "Planning...", "Selecting tools...", "Responding...",
    ]
    assert "".join(d["text"] for e, d in events if e == "token") == "I understood your request."
    cid = events[0][1]["conversation_id"]
    assert len((await client.get(f"/api/conversations/{cid}/messages")).json()) == 2


async def test_clarification_flow(client, wire):
    wire["analysis"] = {"intent": "clarify", "summary": "Unclear", "needs_clarification": True, "clarification_question": "What kind of shop?"}
    pid = await new_project(client)
    r = await client.post("/api/chat", json={"project_id": pid, "message": "make it"})
    assert r.json()["analysis"]["needs_clarification"] is True and r.json()["analysis"]["tasks"] == []


async def test_provider_failure_returns_structured_error_and_keeps_user_message(client, wire):
    wire["status"] = 401
    pid = await new_project(client)
    r = await client.post("/api/chat", json={"project_id": pid, "message": "hello"})
    assert r.status_code == 502
    assert r.json() == {"success": False, "error_code": "PROVIDER_AUTH", "message": "The AI provider rejected the server's credentials.", "retryable": False}
    assert "test-key" not in r.text
    cid = (await client.get(f"/api/projects/{pid}/conversations")).json()[0]["id"]
    assert [m["role"] for m in (await client.get(f"/api/conversations/{cid}/messages")).json()] == ["user"]


async def test_provider_failure_in_stream_emits_error_event(client, wire):
    wire["status"] = 401
    pid = await new_project(client)
    events = parse_sse((await client.post("/api/chat/stream", json={"project_id": pid, "message": "hello"})).text)
    assert events[-1][0] == "error" and events[-1][1]["error_code"] == "PROVIDER_AUTH"
    assert "done" not in [e for e, _ in events]


async def test_validation_and_not_found(client, wire):
    import uuid

    pid = await new_project(client)
    assert (await client.post("/api/chat", json={"project_id": pid, "message": "   "})).status_code == 422
    assert (await client.post("/api/chat", json={"project_id": str(uuid.uuid4()), "message": "hi"})).json()["error_code"] == "NOT_FOUND"
    r = await client.post("/api/chat", json={"project_id": pid, "conversation_id": str(uuid.uuid4()), "message": "hi"})
    assert r.status_code == 404


async def test_unconfigured_server_returns_503(client, monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "")
    monkeypatch.setattr(deps, "_provider", None)
    get_settings.cache_clear()
    try:
        pid = await new_project(client)
        r = await client.post("/api/chat", json={"project_id": pid, "message": "hi"})
        assert r.status_code == 503 and r.json()["error_code"] == "PROVIDER_NOT_CONFIGURED"
        assert (await client.get(f"/api/projects/{pid}/conversations")).json() == []
    finally:
        get_settings.cache_clear()


async def test_unavailable_tool_is_reported_honestly_and_persisted(client, wire):
    # PHASE 4 NOTE: this test originally used a "website" task as a stand-in example of "any capability that
    # isn't built yet". Website generation became real, so the example was switched to "pdf".
    # PHASE 5 NOTE: pdf became real too (Document Agent), so the example moved to "xlsx".
    # PHASE 6 NOTE: xlsx is now real (Excel Agent), so the example moved to "research", which has no scheduled
    # implementation phase and is therefore the most durable stand-in. No assertion below was weakened; only the
    # example task kind changed, each time for the same reason: the previous example became a real capability.
    wire["analysis"] = {**VALID_ANALYSIS, "tasks": [{"id": "t1", "kind": "research", "title": "Market research"}]}
    pid = await new_project(client)
    body = (await client.post("/api/chat", json={"project_id": pid, "message": "Research the market."})).json()
    ex = body["execution"]
    assert (ex["total"], ex["succeeded"], ex["unavailable"]) == (1, 0, 1)
    assert ex["tasks"][0]["error_code"] == "TOOL_NOT_AVAILABLE"
    tasks = (await client.get(f"/api/projects/{pid}/tasks")).json()
    assert len(tasks) == 1 and tasks[0]["status"] == "unavailable"
    assert tasks[0]["kind"] == "research" and tasks[0]["local_id"] == "t1" and tasks[0]["run_id"] == ex["run_id"]
    reply_call = [c for c in wire["calls"] if "tools" not in c][-1]
    assert "Execution results" in reply_call["system"] and "TOOL_NOT_AVAILABLE" in reply_call["system"]
    assert body["message"]["meta"]["run"]["unavailable"] == 1


async def test_dependent_task_is_skipped_when_dependency_unavailable(client, wire):
    # PHASE 4/5/6 NOTE: the dependency task has moved website -> pdf -> xlsx -> research as each became real
    # (see the note on the test above). t2 is skipped because t1 does not succeed, which is what this verifies.
    wire["analysis"] = {
        **VALID_ANALYSIS,
        "tasks": [
            {"id": "t1", "kind": "research", "title": "Market research"},
            {"id": "t2", "kind": "pptx", "title": "Pitch deck", "depends_on": ["t1"]},
        ],
    }
    pid = await new_project(client)
    ex = (await client.post("/api/chat", json={"project_id": pid, "message": "Research and a deck."})).json()["execution"]
    assert (ex["total"], ex["unavailable"], ex["skipped"]) == (2, 1, 1)
    assert [t["status"] for t in ex["tasks"]] == ["unavailable", "skipped"]


async def test_plain_chat_runs_no_tools(client, wire):
    wire["analysis"] = {"intent": "chat", "summary": "greeting"}
    pid = await new_project(client)
    events = parse_sse((await client.post("/api/chat/stream", json={"project_id": pid, "message": "hi"})).text)
    names = [e for e, _ in events]
    assert "plan" not in names and "task_started" not in names and names[-1] == "done"
    assert (await client.get(f"/api/projects/{pid}/tasks")).json() == []


async def test_tools_endpoint_lists_registered_tools(client):
    tools = (await client.get("/api/tools")).json()
    by_name = {t["name"]: t for t in tools}
    assert {"generate_website", "generate_pdf", "generate_docx", "generate_xlsx", "generate_pptx"} <= set(by_name)
    # PHASE 4/5/6 NOTE: generate_website, generate_document and generate_excel are now real; every other
    # capability remains an honest placeholder.
    real = ("generate_website", "generate_document", "generate_excel", "generate_powerpoint", "generate_image")
    assert all(by_name[name]["available"] is True for name in real)
    assert all(t["available"] is False for t in tools if t["name"] not in real)
    assert all("properties" in t["input_schema"] for t in tools)


async def test_tasks_endpoint_404_for_unknown_project(client):
    import uuid

    assert (await client.get(f"/api/projects/{uuid.uuid4()}/tasks")).status_code == 404


async def test_clarification_with_tasks_does_not_execute_anything(client, wire):
    wire["analysis"] = {**VALID_ANALYSIS, "intent": "clarify", "needs_clarification": True, "clarification_question": "Which shop?"}
    pid = await new_project(client)
    body = (await client.post("/api/chat", json={"project_id": pid, "message": "make a site"})).json()
    assert body["execution"] is None
    assert (await client.get(f"/api/projects/{pid}/tasks")).json() == []


# ---------------------------------------------------------------------------
# Phase 4: real, end-to-end website generation and conversational editing,
# driven entirely through the existing chat/orchestrator stack (no shortcuts).
# ---------------------------------------------------------------------------

async def test_website_generation_actually_succeeds_through_chat(client, wire, tmp_path):
    pid = await new_project(client)
    body = (await client.post("/api/chat", json={"project_id": pid, "message": "Create a website for my clothing shop."})).json()
    ex = body["execution"]
    assert ex["succeeded"] == 1 and ex["total"] == 1
    task = ex["tasks"][0]
    assert task["status"] == "succeeded" and task["error_code"] is None

    tasks = (await client.get(f"/api/projects/{pid}/tasks")).json()
    assert tasks[0]["status"] == "succeeded" and tasks[0]["result"]["data"]["project_type"] == "static"

    sites = (await client.get(f"/api/projects/{pid}/websites")).json()
    assert len(sites) == 1 and sites[0]["status"] == "ready" and "index.html" in sites[0]["files"]

    # the reply must reflect real success, not the old "nothing has been created yet" placeholder language
    reply_call = [c for c in wire["calls"] if "tools" not in c][-1]
    assert "succeeded" in reply_call["system"].lower() or "Zenkart" in reply_call["system"]


async def test_conversational_edit_modifies_the_same_website_not_a_new_one(client, wire):
    pid = await new_project(client)
    first = await client.post("/api/chat", json={"project_id": pid, "message": "Create a website for my clothing shop."})
    conv_id = first.json()["conversation_id"]
    assert first.json()["execution"]["succeeded"] == 1

    wire["analysis"] = {
        "intent": "modify", "summary": "Change the navbar color.",
        "tasks": [{"id": "t1", "kind": "website", "title": "Change the navbar to dark blue",
                   "requirements": ["dark blue navbar"], "parameters": {"action": "modify"}, "depends_on": []}],
        "needs_clarification": False, "clarification_question": None, "project_type_hint": "website",
    }
    second = await client.post("/api/chat", json={"project_id": pid, "conversation_id": conv_id, "message": "Change the navbar to dark blue."})
    ex2 = second.json()["execution"]
    assert ex2["succeeded"] == 1 and ex2["tasks"][0]["error_code"] is None

    sites = (await client.get(f"/api/projects/{pid}/websites")).json()
    assert len(sites) == 1  # the edit updated the existing website rather than creating a second one


async def test_website_export_and_preview_are_reachable_after_chat_generation(client, wire):
    pid = await new_project(client)
    body = (await client.post("/api/chat", json={"project_id": pid, "message": "Create a website for my clothing shop."})).json()
    assert body["execution"]["succeeded"] == 1
    site = (await client.get(f"/api/projects/{pid}/websites")).json()[0]

    preview = (await client.get(f"/api/projects/{pid}/websites/{site['id']}/preview")).json()
    assert preview["status"] == "ready" and preview["preview_url"]

    export = (await client.get(f"/api/projects/{pid}/websites/{site['id']}/export")).json()
    assert export["success"] is True and export["zip_path"]


# ---------------------------------------------------------------------------
# Phase 5: real, end-to-end PDF/DOCX generation and conversational editing,
# driven entirely through the existing chat/orchestrator stack (no shortcuts).
# ---------------------------------------------------------------------------

async def test_pdf_generation_actually_succeeds_through_chat(client, wire):
    wire["analysis"] = {
        "intent": "create", "summary": "Notes about ML.",
        "tasks": [{"id": "t1", "kind": "pdf", "title": "Notes about Machine Learning", "requirements": [], "parameters": {}, "depends_on": []}],
        "needs_clarification": False, "clarification_question": None, "project_type_hint": "document",
    }
    pid = await new_project(client)
    body = (await client.post("/api/chat", json={"project_id": pid, "message": "Create a PDF with notes about ML."})).json()
    ex = body["execution"]
    assert ex["succeeded"] == 1 and ex["tasks"][0]["error_code"] is None

    docs = (await client.get(f"/api/projects/{pid}/documents")).json()
    assert len(docs) == 1 and docs[0]["status"] == "ready" and docs[0]["formats"] == ["pdf"]
    assert any(f.endswith(".pdf") for f in docs[0]["files"])


async def test_docx_generation_actually_succeeds_through_chat(client, wire):
    wire["analysis"] = {
        "intent": "create", "summary": "Resume.",
        "tasks": [{"id": "t1", "kind": "docx", "title": "Professional resume", "requirements": [], "parameters": {}, "depends_on": []}],
        "needs_clarification": False, "clarification_question": None, "project_type_hint": "document",
    }
    wire["document_spec"] = {**wire["document_spec"], "formats": ["docx"]}
    pid = await new_project(client)
    ex = (await client.post("/api/chat", json={"project_id": pid, "message": "Create my resume in Word."})).json()["execution"]
    assert ex["succeeded"] == 1
    docs = (await client.get(f"/api/projects/{pid}/documents")).json()
    assert docs[0]["formats"] == ["docx"] and any(f.endswith(".docx") for f in docs[0]["files"])


async def test_both_formats_requested_together_produce_one_document_two_files(client, wire):
    wire["analysis"] = {
        "intent": "create", "summary": "Both formats.",
        "tasks": [
            {"id": "t1", "kind": "pdf", "title": "Business plan", "requirements": [], "parameters": {}, "depends_on": []},
            {"id": "t2", "kind": "docx", "title": "Business plan", "requirements": [], "parameters": {}, "depends_on": []},
        ],
        "needs_clarification": False, "clarification_question": None, "project_type_hint": "document",
    }
    pid = await new_project(client)
    ex = (await client.post("/api/chat", json={"project_id": pid, "message": "Create both PDF and DOCX versions."})).json()["execution"]
    assert ex["succeeded"] == 2

    docs = (await client.get(f"/api/projects/{pid}/documents")).json()
    assert len(docs) == 1  # one document, not two
    assert sorted(docs[0]["formats"]) == ["docx", "pdf"]
    assert sum(f.endswith(".pdf") for f in docs[0]["files"]) == 1
    assert sum(f.endswith(".docx") for f in docs[0]["files"]) == 1


async def test_conversational_document_edit_bumps_version_not_a_new_document(client, wire):
    wire["analysis"] = {
        "intent": "create", "summary": "Notes.",
        "tasks": [{"id": "t1", "kind": "pdf", "title": "Notes about ML", "requirements": [], "parameters": {}, "depends_on": []}],
        "needs_clarification": False, "clarification_question": None, "project_type_hint": "document",
    }
    pid = await new_project(client)
    first = await client.post("/api/chat", json={"project_id": pid, "message": "Create a PDF with notes about ML."})
    conv_id = first.json()["conversation_id"]
    assert first.json()["execution"]["succeeded"] == 1

    wire["analysis"] = {
        "intent": "modify", "summary": "Add a conclusion.",
        "tasks": [{"id": "t1", "kind": "pdf", "title": "Add a conclusion section",
                   "requirements": ["conclusion"], "parameters": {"action": "modify"}, "depends_on": []}],
        "needs_clarification": False, "clarification_question": None, "project_type_hint": "document",
    }
    wire["document_edit_plan"] = {
        "summary": "added conclusion",
        "specification": {**wire["document_spec"], "sections": [
            *wire["document_spec"]["sections"],
            {"heading": "Conclusion", "level": 1, "paragraphs": ["In summary, ML is powerful."], "bullets": [],
             "numbered": [], "table": None, "quote": None, "code": None, "page_break_after": False},
        ]},
    }
    second = await client.post("/api/chat", json={"project_id": pid, "conversation_id": conv_id, "message": "Add a conclusion."})
    ex2 = second.json()["execution"]
    assert ex2["succeeded"] == 1

    docs = (await client.get(f"/api/projects/{pid}/documents")).json()
    assert len(docs) == 1 and docs[0]["version"] == 2  # edited the same document, didn't create a second one


# ---------------------------------------------------------------------------
# Phase 6: real, end-to-end Excel generation and conversational editing,
# driven entirely through the existing chat/orchestrator stack (no shortcuts).
# ---------------------------------------------------------------------------

def _analysis(*tasks, intent="create"):
    return {"intent": intent, "summary": "s", "tasks": list(tasks), "needs_clarification": False,
            "clarification_question": None, "project_type_hint": None}


def _xlsx_task(title="Sales report", action=None):
    return {"id": "t1", "kind": "xlsx", "title": title, "requirements": [], "depends_on": [],
            "parameters": {"action": action} if action else {}}


async def test_excel_generation_actually_succeeds_through_chat(client, wire):
    wire["analysis"] = _analysis(_xlsx_task())
    pid = await new_project(client)
    ex = (await client.post("/api/chat", json={"project_id": pid, "message": "Create an Excel sales report."})).json()["execution"]
    assert ex["succeeded"] == 1 and ex["tasks"][0]["error_code"] is None

    books = (await client.get(f"/api/projects/{pid}/excels")).json()
    assert len(books) == 1 and books[0]["status"] == "ready" and books[0]["sheet_names"] == ["Sales"]

    export = await client.get(f"/api/projects/{pid}/excels/{books[0]['id']}/export")
    import openpyxl
    from io import BytesIO

    assert openpyxl.load_workbook(BytesIO(export.content))["Sales"]["B4"].value == "=SUM(B2:B3)"


async def test_multi_turn_excel_editing_edits_the_same_workbook(client, wire):
    wire["analysis"] = _analysis(_xlsx_task())
    pid = await new_project(client)
    first = await client.post("/api/chat", json={"project_id": pid, "message": "Create an Excel sales report."})
    conv_id = first.json()["conversation_id"]

    with_summary = {**wire["excel_spec"], "sheets": [
        *wire["excel_spec"]["sheets"],
        {"name": "Summary", "headers": ["Metric", "Value"], "rows": [["Total", "=SUM(Sales!B2:B3)"]], "column_widths": {},
         "number_formats": {}, "freeze_panes": None, "auto_filter": False, "bold_header": True, "merged_ranges": [],
         "table": None, "charts": []},
    ]}
    wire["analysis"] = _analysis(_xlsx_task("Add a Summary worksheet", action="modify"), intent="modify")
    wire["excel_edit_plan"] = {"summary": "added Summary", "specification": with_summary}
    second = await client.post("/api/chat", json={"project_id": pid, "conversation_id": conv_id, "message": "Add a Summary worksheet."})
    assert second.json()["execution"]["succeeded"] == 1

    wire["excel_edit_plan"] = {"summary": "again", "specification": {**with_summary, "title": "Sales Report v3"}}
    wire["analysis"] = _analysis(_xlsx_task("Rename the report", action="modify"), intent="modify")
    third = await client.post("/api/chat", json={"project_id": pid, "conversation_id": conv_id, "message": "Retitle it."})
    assert third.json()["execution"]["succeeded"] == 1

    books = (await client.get(f"/api/projects/{pid}/excels")).json()
    assert len(books) == 1  # always the same workbook
    assert books[0]["version"] == 3 and books[0]["title"] == "Sales Report v3" and books[0]["sheet_names"] == ["Sales", "Summary"]
    assert books[0]["files"] == ["sales-report.xlsx"]  # one stable file across all edits


async def test_website_document_and_excel_agents_coexist_in_one_run(client, wire):
    wire["analysis"] = _analysis(
        {"id": "t1", "kind": "website", "title": "Shop site", "requirements": [], "parameters": {}, "depends_on": []},
        {"id": "t2", "kind": "pdf", "title": "Business plan", "requirements": [], "parameters": {}, "depends_on": []},
        {"id": "t3", "kind": "xlsx", "title": "Inventory", "requirements": [], "parameters": {}, "depends_on": []},
    )
    pid = await new_project(client)
    ex = (await client.post("/api/chat", json={"project_id": pid, "message": "Site, plan and inventory."})).json()["execution"]
    assert (ex["total"], ex["succeeded"], ex["failed"], ex["unavailable"]) == (3, 3, 0, 0)

    assert len((await client.get(f"/api/projects/{pid}/websites")).json()) == 1
    assert len((await client.get(f"/api/projects/{pid}/documents")).json()) == 1
    assert len((await client.get(f"/api/projects/{pid}/excels")).json()) == 1

    # a later Excel edit must find the Excel workbook even though website/document state was written in the same run
    wire["analysis"] = _analysis(_xlsx_task("Add a total row", action="modify"), intent="modify")
    edited = (await client.post("/api/chat", json={"project_id": pid, "message": "Add a total row."})).json()["execution"]
    assert edited["succeeded"] == 1
    assert (await client.get(f"/api/projects/{pid}/excels")).json()[0]["version"] == 2
    assert (await client.get(f"/api/projects/{pid}/documents")).json()[0]["version"] == 1  # untouched


async def test_oversized_excel_request_fails_honestly_through_chat(client, wire):
    wire["analysis"] = _analysis(_xlsx_task())
    huge_rows = [[f"row{i}", str(i)] for i in range(5001)]  # exceeds the default 5000-row limit
    wire["excel_spec"] = {**wire["excel_spec"], "sheets": [{**wire["excel_spec"]["sheets"][0], "rows": huge_rows}]}
    pid = await new_project(client)
    ex = (await client.post("/api/chat", json={"project_id": pid, "message": "A giant spreadsheet."})).json()["execution"]
    assert ex["failed"] == 1 and ex["succeeded"] == 0
    assert (await client.get(f"/api/projects/{pid}/excels")).json() == []  # nothing claimed to exist


# ---------------------------------------------------------------------------
# Phase 7: real, end-to-end PowerPoint generation and conversational editing,
# driven entirely through the existing chat/orchestrator stack (no shortcuts).
# ---------------------------------------------------------------------------

def _pptx_task(title="AI overview deck", action=None):
    return {"id": "t1", "kind": "pptx", "title": title, "requirements": [], "depends_on": [],
            "parameters": {"action": action} if action else {}}


async def test_pptx_generation_actually_succeeds_through_chat(client, wire):
    wire["analysis"] = _analysis(_pptx_task())
    pid = await new_project(client)
    ex = (await client.post("/api/chat", json={"project_id": pid, "message": "Create a presentation about AI."})).json()["execution"]
    assert ex["succeeded"] == 1 and ex["tasks"][0]["error_code"] is None

    decks = (await client.get(f"/api/projects/{pid}/ppts")).json()
    assert len(decks) == 1 and decks[0]["status"] == "ready" and decks[0]["slide_count"] == 2

    import io

    from pptx import Presentation as PptxDocument

    export = await client.get(f"/api/projects/{pid}/ppts/{decks[0]['id']}/export")
    assert len(PptxDocument(io.BytesIO(export.content)).slides) == 2


async def test_multi_turn_pptx_editing_edits_the_same_presentation(client, wire):
    wire["analysis"] = _analysis(_pptx_task())
    pid = await new_project(client)
    first = await client.post("/api/chat", json={"project_id": pid, "message": "Create a presentation about AI."})
    conv_id = first.json()["conversation_id"]

    with_section = {**wire["pptx_spec"], "slides": [*wire["pptx_spec"]["slides"], {
        "layout": "section", "title": "Conclusion", "subtitle": None, "body": [], "notes": None, "table": None,
        "chart": None, "diagram_steps": [], "left_column": [], "right_column": [], "quote": None,
        "quote_author": None, "image_path": None,
    }]}
    wire["analysis"] = _analysis(_pptx_task("Add a conclusion slide", action="modify"), intent="modify")
    wire["pptx_edit_plan"] = {"summary": "added conclusion", "specification": with_section}
    second = await client.post("/api/chat", json={"project_id": pid, "conversation_id": conv_id, "message": "Add a conclusion slide."})
    assert second.json()["execution"]["succeeded"] == 1

    wire["pptx_edit_plan"] = {"summary": "retitled", "specification": {**with_section, "title": "AI Overview v3"}}
    wire["analysis"] = _analysis(_pptx_task("Retitle it", action="modify"), intent="modify")
    third = await client.post("/api/chat", json={"project_id": pid, "conversation_id": conv_id, "message": "Retitle it."})
    assert third.json()["execution"]["succeeded"] == 1

    decks = (await client.get(f"/api/projects/{pid}/ppts")).json()
    assert len(decks) == 1  # always the same presentation
    assert decks[0]["version"] == 3 and decks[0]["title"] == "AI Overview v3" and decks[0]["slide_count"] == 3
    assert decks[0]["files"] == ["ai-overview.pptx"]  # one stable file across all edits


async def test_all_four_content_agents_coexist_in_one_run(client, wire):
    wire["analysis"] = _analysis(
        {"id": "t1", "kind": "website", "title": "Shop site", "requirements": [], "parameters": {}, "depends_on": []},
        {"id": "t2", "kind": "pdf", "title": "Business plan", "requirements": [], "parameters": {}, "depends_on": []},
        {"id": "t3", "kind": "xlsx", "title": "Inventory", "requirements": [], "parameters": {}, "depends_on": []},
        {"id": "t4", "kind": "pptx", "title": "Pitch deck", "requirements": [], "parameters": {}, "depends_on": []},
    )
    pid = await new_project(client)
    ex = (await client.post("/api/chat", json={"project_id": pid, "message": "Site, plan, inventory and a deck."})).json()["execution"]
    assert (ex["total"], ex["succeeded"], ex["failed"], ex["unavailable"]) == (4, 4, 0, 0)

    assert len((await client.get(f"/api/projects/{pid}/websites")).json()) == 1
    assert len((await client.get(f"/api/projects/{pid}/documents")).json()) == 1
    assert len((await client.get(f"/api/projects/{pid}/excels")).json()) == 1
    assert len((await client.get(f"/api/projects/{pid}/ppts")).json()) == 1

    # a later PPTX-only edit must find the presentation without disturbing the other three agents' state
    wire["analysis"] = _analysis(_pptx_task("Add a summary slide", action="modify"), intent="modify")
    edited = (await client.post("/api/chat", json={"project_id": pid, "message": "Add a summary slide."})).json()["execution"]
    assert edited["succeeded"] == 1
    assert (await client.get(f"/api/projects/{pid}/ppts")).json()[0]["version"] == 2
    assert (await client.get(f"/api/projects/{pid}/excels")).json()[0]["version"] == 1  # untouched
    assert (await client.get(f"/api/projects/{pid}/documents")).json()[0]["version"] == 1  # untouched


async def test_oversized_pptx_request_fails_honestly_through_chat(client, wire):
    wire["analysis"] = _analysis(_pptx_task())
    too_many = [{"layout": "title_content", "title": f"S{i}", "subtitle": None, "body": ["x"], "notes": None,
                 "table": None, "chart": None, "diagram_steps": [], "left_column": [], "right_column": [],
                 "quote": None, "quote_author": None, "image_path": None} for i in range(101)]
    wire["pptx_spec"] = {**wire["pptx_spec"], "slides": too_many}
    pid = await new_project(client)
    ex = (await client.post("/api/chat", json={"project_id": pid, "message": "A huge deck."})).json()["execution"]
    assert ex["failed"] == 1 and ex["succeeded"] == 0
    assert (await client.get(f"/api/projects/{pid}/ppts")).json() == []  # nothing claimed to exist


# ---------------------------------------------------------------------------
# Phase 8: real, end-to-end image generation and conversational editing,
# driven entirely through the existing chat/orchestrator stack (no shortcuts).
# ---------------------------------------------------------------------------

def _image_task(title="Robot logo", kind="image_generate", action=None):
    return {"id": "t1", "kind": kind, "title": title, "requirements": [], "depends_on": [],
            "parameters": {"action": action} if action else {}}


async def test_image_generation_actually_succeeds_through_chat(client, wire):
    wire["analysis"] = _analysis(_image_task())
    pid = await new_project(client)
    ex = (await client.post("/api/chat", json={"project_id": pid, "message": "Create a robot logo."})).json()["execution"]
    assert ex["succeeded"] == 1 and ex["tasks"][0]["error_code"] is None

    images = (await client.get(f"/api/projects/{pid}/images")).json()
    assert len(images) == 1 and images[0]["status"] == "ready" and images[0]["format"] == "png"

    export = await client.get(f"/api/projects/{pid}/images/{images[0]['id']}/export")
    assert export.status_code == 200 and export.headers["content-type"] == "image/png"


async def test_logo_request_routes_to_image_tool_through_chat(client, wire):
    wire["analysis"] = _analysis(_image_task(kind="logo"))
    pid = await new_project(client)
    ex = (await client.post("/api/chat", json={"project_id": pid, "message": "Create a logo for my shop."})).json()["execution"]
    assert ex["succeeded"] == 1
    assert (await client.get(f"/api/projects/{pid}/images")).json()[0]["operation"] == "generate"


async def test_multi_turn_image_editing_versions_the_same_asset(client, wire):
    wire["analysis"] = _analysis(_image_task())
    pid = await new_project(client)
    first = await client.post("/api/chat", json={"project_id": pid, "message": "Create a robot logo."})
    conv_id = first.json()["conversation_id"]

    wire["analysis"] = _analysis(_image_task("Remove the background", kind="image_edit"), intent="modify")
    wire["image_edit_plan"] = {"summary": "edited", "specification": {**_DEFAULT_IMAGE_SPEC, "operation": "edit",
                                                                       "prompt": "Remove the background"}}
    second = await client.post("/api/chat", json={"project_id": pid, "conversation_id": conv_id, "message": "Remove the background."})
    assert second.json()["execution"]["succeeded"] == 1

    images = (await client.get(f"/api/projects/{pid}/images")).json()
    assert len(images) == 1  # the same asset, versioned
    assert images[0]["version"] == 2 and images[0]["operation"] == "edit"
    assert len(images[0]["files"]) == 2  # original preserved alongside the edit


async def test_generate_multiple_variations_in_one_request(client, wire):
    wire["analysis"] = _analysis(_image_task())
    wire["image_spec"] = {**_DEFAULT_IMAGE_SPEC, "number_of_images": 4}
    pid = await new_project(client)
    ex = (await client.post("/api/chat", json={"project_id": pid, "message": "Generate 4 variations of a robot logo."})).json()["execution"]
    assert ex["succeeded"] == 1
    images = (await client.get(f"/api/projects/{pid}/images")).json()
    assert len(images[0]["files"]) == 4


async def test_image_edit_without_a_prior_image_reports_missing_input_honestly(client, wire):
    wire["analysis"] = _analysis(_image_task("Edit it", kind="image_edit"))
    # No prior image exists in project_state, so ImageTool._create() runs. This test exercises its guard against
    # the model insisting on operation="edit" anyway when there is nothing to edit.
    wire["image_spec"] = {**_DEFAULT_IMAGE_SPEC, "operation": "edit"}
    pid = await new_project(client)
    ex = (await client.post("/api/chat", json={"project_id": pid, "message": "Edit the robot image."})).json()["execution"]
    assert ex["failed"] == 1 and ex["tasks"][0]["error_code"] == "MISSING_INPUT_IMAGE"
    assert (await client.get(f"/api/projects/{pid}/images")).json() == []


async def test_all_five_content_agents_coexist_in_one_run(client, wire):
    """CRITICAL regression test: Website + Document + Excel + PowerPoint + Image tasks in a single orchestrator
    run, through the SAME tool registry, each correctly keyed under its own project_state slot."""
    wire["analysis"] = _analysis(
        {"id": "t1", "kind": "website", "title": "Shop site", "requirements": [], "parameters": {}, "depends_on": []},
        {"id": "t2", "kind": "pdf", "title": "Business plan", "requirements": [], "parameters": {}, "depends_on": []},
        {"id": "t3", "kind": "xlsx", "title": "Inventory", "requirements": [], "parameters": {}, "depends_on": []},
        {"id": "t4", "kind": "pptx", "title": "Pitch deck", "requirements": [], "parameters": {}, "depends_on": []},
        {"id": "t5", "kind": "image_generate", "title": "Hero image", "requirements": [], "parameters": {}, "depends_on": []},
    )
    pid = await new_project(client)
    ex = (await client.post("/api/chat", json={"project_id": pid, "message": "Site, plan, inventory, deck and a hero image."})).json()["execution"]
    assert (ex["total"], ex["succeeded"], ex["failed"], ex["unavailable"]) == (5, 5, 0, 0)

    assert len((await client.get(f"/api/projects/{pid}/websites")).json()) == 1
    assert len((await client.get(f"/api/projects/{pid}/documents")).json()) == 1
    assert len((await client.get(f"/api/projects/{pid}/excels")).json()) == 1
    assert len((await client.get(f"/api/projects/{pid}/ppts")).json()) == 1
    assert len((await client.get(f"/api/projects/{pid}/images")).json()) == 1

    # a later image-only edit must find the image without disturbing the other four agents' state
    wire["analysis"] = _analysis(_image_task("Make it darker", kind="image_edit"), intent="modify")
    wire["image_edit_plan"] = {"summary": "s", "specification": {**_DEFAULT_IMAGE_SPEC, "operation": "edit", "prompt": "Make it darker"}}
    edited = (await client.post("/api/chat", json={"project_id": pid, "message": "Make the hero image darker."})).json()["execution"]
    assert edited["succeeded"] == 1
    assert (await client.get(f"/api/projects/{pid}/images")).json()[0]["version"] == 2
    assert (await client.get(f"/api/projects/{pid}/ppts")).json()[0]["version"] == 1  # untouched
    assert (await client.get(f"/api/projects/{pid}/excels")).json()[0]["version"] == 1  # untouched
    assert (await client.get(f"/api/projects/{pid}/documents")).json()[0]["version"] == 1  # untouched
