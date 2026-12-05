# ULTRON_01 Architecture

UI (Next.js) -> REST/SSE -> FastAPI -> Orchestrator -> Agents (chat, website, code, pdf, docx, excel, ppt, image)
-> Tools (typed schemas) -> Validation -> Error correction -> Output manager -> storage + PostgreSQL.

Layers (backend/app): `api` (routes only) -> `services`/`agents` (logic) -> `repositories` (all DB access) -> `models`.
`providers/` holds the ModelProvider abstraction (Claude, OpenAI, Groq, Ollama) chosen by `LLM_PROVIDER`.
`tools/` holds structured-schema tools the orchestrator calls. Untrusted generated code runs only in a sandbox (Phase 10).
The browser only talks to Next.js; `/api/*` is proxied server-side so the backend URL and secrets are never exposed.

## Phase 9A: project context and memory foundation
`Project.state` remains project-isolated JSON and is updated through `ProjectRepository`; all state patches must be
strictly JSON-compatible and the merged state is capped at 65,536 encoded UTF-8 bytes. Explicit project context is
stored at `state["context"]` and exposed through the project context API. It cannot access files or execute code.
The new `Memory` entity stores a controlled memory type, content, optional conversation association, JSON metadata,
optional importance, and timestamps. `MemoryRepository` performs project-filtered queries and `MemoryService`
validates project/conversation ownership before CRUD operations. Migration `9a2f14c6d801` adds the `memories` table after the Phase 8 head.

## Phase 9B: memory retrieval and conversation summaries
`MemoryRetrievalService` uses a project filter plus either project-level or current-conversation scope. It considers at
most 200 candidates, combines query-token overlap, optional importance, and recency in deterministic ranking, then
returns a configured bounded number (default 8, maximum 20). `MemoryContextBuilder` removes duplicate content and
produces an 8,000-character maximum reference block. The chat service adds the block only when it has content, so chat
without stored memories retains its existing prompts and flow.

`ConversationSummaryService` uses the existing `LLMProvider.complete()` contract. Summaries are bounded to 4,000
characters and stored in the existing JSON `Project.state["conversation_summaries"]` namespace, keeping Phase 9B
schema/migration-free and preserving the pinned Phase 9A Alembic head. Empty conversations do not call the provider;
fresh summaries are reused until messages change; summarization inputs are bounded to 200 messages and 24,000
characters. Chat reads stored summaries as part of its same bounded context but never creates summaries automatically.

Vector/embedding retrieval is NOT implemented. Phase 9C added the Advanced Workspace / Artifact registry; the Phase 9D
integration flow is described below. No orchestrator redesign or agent rewrite is part of Phase 9B.

## Phase 9C: Advanced Workspace / Artifacts
`Artifact` is project-scoped and stores a controlled artifact category (`pdf`, `docx`, `xlsx`, `pptx`, `image`, or
`website`), a logical location, bounded JSON metadata, and created/updated timestamps. `ArtifactVersion` stores each
immutable version number, logical location, metadata, and creation time. Repository queries scope versions through
their owning artifact; service reads additionally verify project ownership. Version one is created with each artifact,
and the latest version is selected by descending version number.

The artifact service confines logical locations to `storage/projects/<project_id>/artifacts/<artifact_workspace_id>/`
and stores only relative locations such as `versions/1/report.pdf`; it does not accept absolute filesystem paths or
perform arbitrary file reads/writes. Existing `Workspace.resolve()` traversal and symlink checks are reused. Metadata
is strict JSON capped at 16,384 encoded bytes. Migration `d3a9c6f10b42` adds artifact and artifact-version tables after
the Phase 9A memory migration. Existing generation agents and orchestrator wiring are unchanged. Artifact registrations
store logical locations and metadata only; existing generation outputs are not automatically registered or copied into
artifact workspaces.

Vector/embedding retrieval is still NOT implemented. Phase 9D integrates the bounded project context, Phase 9B memory
and conversation summary, and relevant Phase 9C artifact metadata into chat and the existing orchestrator path.

## Phase 2: AI foundation
`providers/base.py` defines `LLMProvider` (complete, stream, structured) plus shared HTTP retry/timeout/error handling.
`AnthropicProvider` (Claude) and `OpenAICompatibleProvider` (OpenAI, Groq, Ollama) implement it; `factory.build_provider` picks one from config.
Structured output = forced tool call validated by Pydantic, with one repair retry. `agents/prompts.py` holds prompts;
`schemas/understanding.py` defines `RequestAnalysis` (the plan handed to the Phase 3 orchestrator); `services/chat_service.py`
runs analyse -> stream reply -> persist, emitting SSE events. Routes: `api/routes/chat.py`.

## Phase 3: orchestrator
`tools/` : `Tool` interface (structured input schema, `ToolResult`), `ToolRegistry` (task kind -> tool). Every capability that is not built
yet is an `UnavailableTool` that returns status `unavailable` and creates nothing. Later phases call `registry.register(real_tool)`.
`agents/planner.py` : RequestAnalysis -> ordered ExecutionPlan (dependencies first, cycles/unknown deps rejected).
`agents/orchestrator.py` : runs the plan step by step, persists `Task` and `AgentExecution` rows, enforces a per-task timeout, retries
retryable failures (max `TASK_MAX_ATTEMPTS`), skips tasks whose dependencies did not succeed, and streams `plan`, `task_started`,
`task_retrying`, `task_finished`, `run_completed` events. The chat reply is generated AFTER execution and is given the real results,
so it cannot claim work that no tool performed.
Not yet present: validation and auto-correction agents (they attach to the retry loop in Phase 4+), parallel execution of independent tasks.

Status: Phases 1-3 done. Website, document, spreadsheet, presentation and image tools are placeholders until Phases 4-8.

## Phase 9D: unified conversation context integration
Before analysis/tool execution, `ConversationContextBuilder` validates project and conversation ownership, retrieves at
most the configured Phase 9B memories, selects only the current conversation's summary, and ranks a bounded set of
project-scoped artifact metadata by deterministic text overlap. It includes the bounded explicit project context and
current user message for tools. Reference data is deduplicated and capped at 10,000 characters before addition to the
existing analysis and reply system prompts. The user message itself remains in normal chat history rather than being
duplicated in prompt context.

The chat service passes the assembled JSON-safe context to tools under
`ToolContext.project_state["phase9d_context"]`; the existing orchestrator and tool interfaces are unchanged. Existing
project-state fields still reach tools. Generic LLM project-state prompt serialization omits project context (included
in the assembled reference block) and the conversation summaries map (which may contain other conversation summaries),
preventing duplicate context and cross-conversation disclosure. Artifact context contains only registered
name/type/logical location/metadata; context assembly never resolves, opens, reads, or executes artifact files. Empty
stored context produces no extra prompt block and an empty reference context for tools. No memory is automatically
created, and explicit summary endpoints retain their behavior.

No Phase 9D migration is needed. Vector/embedding retrieval remains unimplemented; Phase 9E hardening is described below.

## Phase 9E: Security and production hardening
When `APP_ENV=production`, project-scoped API routes require a project capability bearer token or the configured
administrator bearer key. Project tokens are generated with secure randomness; only SHA-256 hashes are persisted,
and tokens are returned only on create/rotation. `API_ADMIN_KEY` is required to administer projects and should be
supplied through deployment secrets, never committed. Existing projects are migrated with a nullable token hash and
must have an administrator issue a token before direct project-token access. Development mode preserves the
existing unauthenticated behavior.

Project authorization is applied at router boundaries and the chat body routes validate project access before
resolving provider services. Workspace inputs reject unsafe absolute/traversal paths, invalid filenames, reserved
Windows names, and symbolic-link path components; workspace listings do not follow symlinks. Stored context is
explicitly marked as untrusted reference material in the chat prompt, and API errors avoid echoing unsafe paths or
secrets. Migration `e1b7a4c93d20` adds project access-key hashes after the Phase 9C head. This does not add user
accounts or ownership identity; project tokens act as per-project capabilities, and production deployments must
protect token delivery and the administrator key.


## Phase 4: Website Agent
`schemas/website.py` : `WebsiteSpecification` (structured requirements), `GenerationResult`, `ValidationResult`, `ExecResult`,
`WebsiteBuildOutcome`, `EditPlan`, `WebsiteArtifact`.
`services/workspace.py` : `WorkspaceManager`/`Workspace` — every website lives at
`storage/projects/<project_id>/websites/<workspace_id>/`. All paths are re-validated on every read/write/resolve; `..`,
absolute paths, and drive letters are rejected (`WorkspaceSecurityError`). File count and per-file size are capped
(`WorkspaceLimitError`).
`services/website_generator.py` : `decide_project_type()` (deterministic: explicit user choice > SEO/SSR keywords -> nextjs >
interactive/component keywords or many pages/features -> react > static) and real file generation for all three project types.
`services/website_validator.py` : required-file, non-empty, HTML-shape and JSON-parse checks; no dependency install, no
code execution.
`services/executors.py` : `WorkspaceExecutor` ABC. `StaticExecutor` (no-op). `NodeProjectExecutor` runs a FIXED argv
(`npm install`, `npm run build`) via `asyncio.create_subprocess_exec` — never `shell=True`, never a user-supplied command
string, minimal environment, hard timeout. `FutureSandboxExecutor` is an unwired placeholder for the Phase 10 container sandbox.
`agents/website_agent.py` : derives a `WebsiteSpecification` via the existing `LLMProvider.structured()` mechanism, generates,
validates, builds, and runs a bounded, rule-based auto-fix loop (regenerates any file validation flagged, up to
`WEBSITE_MAX_FIX_ATTEMPTS`; every attempt recorded). Also handles conversational edits: sends the model every current file plus
the instruction, gets back only the files that must change (`EditPlan`), writes them through the same path-checked workspace.
`tools/website_tool.py` : the `Tool` the orchestrator actually calls (kind `website`), replacing the Phase 3 placeholder.
Chooses create vs. edit by checking `project_state["website"]` (set via the new `ToolResult.state_patch` mechanism, persisted
by the orchestrator through `ProjectRepository.update_state` after any task succeeds) — this is how "change the navbar to dark
blue" finds and edits the same website a prior turn created, using Phase 3's existing project-memory system unchanged.
`services/zip_export.py`, `services/preview.py` : ZIP packaging (re-validates every path) and preview (static sites are served
read-only from their workspace; React/Next.js previews honestly report `unavailable` until a real sandboxed dev server
exists — no fake preview URLs).
New table: `websites`. `tasks` gained no further columns in this phase (run_id/local_id/result were Phase 3).

Status: Phases 1-4 done. PDF, DOCX, XLSX, PPTX and image tools remain honest placeholders, to be built in Phases 5-8 using the
same Tool/ToolRegistry pattern the Website Agent demonstrates.


## Phase 5: Document Agent (PDF + DOCX)
`schemas/document.py` : `DocumentSpecification` (title, sections, formats, styling) is the single source of truth both
renderers consume — generation never depends on the LLM at render time. `DocumentSection` supports headings, paragraphs,
bullet/numbered lists, a table, a quote and a code block; each section must carry at least one piece of content.
`services/document_generator.py` : real rendering, no placeholders. PDF uses ReportLab's Platypus/flowable API (never
fixed-coordinate drawing), with a page-number/title footer via `onFirstPage`/`onLaterPages`, and escapes all user text
against ReportLab's mini-XML markup. DOCX uses python-docx, including a real `PAGE` field in the footer (via the
documented low-level OOXML pattern) and a genuine table. Both always write through `Workspace.write_bytes()`, so the
Phase 4 traversal/size/count limits apply identically to documents.
`services/document_validator.py` : PDF is checked for the `%PDF-` header and a `%%EOF` trailer within the last 2KB (catches
truncation); DOCX is checked as a real ZIP containing `word/document.xml` and `[Content_Types].xml`. Never "file exists" alone.
`agents/document_agent.py` : derives a `DocumentSpecification` via the existing `LLMProvider.structured()` mechanism
(tool name `submit_document_specification`, distinct from the Website Agent's `submit_specification` to avoid any
ambiguity), renders + validates (LLM-free, deterministic), and edits via `submit_document_edit`, which returns a
complete replacement specification rather than a diff.
`tools/document_tool.py` : ONE tool registered for BOTH the `pdf` and `docx` task kinds — this is what lets "create
both PDF and DOCX" (two tasks, one per kind, in the same orchestrator run) end up as one `Document` row with two files
rather than two unrelated documents. Uses `Workspace`'s new `category="documents"` parameter (an additive, default-preserving
change to the Phase 4 `Workspace`/`WorkspaceManager` API — existing website call sites are untouched).
Dispatch inside `DocumentTool.run()`, all via the existing `project_state` mechanism from Phase 4:
- no `document` in project state -> create (derives a new specification, renders the requested format)
- `document` present, task parameters `action != "modify"` -> render an ADDITIONAL format from the SAME stored
  specification (covers both "also export as DOCX" and the "both formats" case above)
- `document` present, `action == "modify"` -> edit: derive a new specification via the LLM, then regenerate every
  format already tracked for that document (so PDF and DOCX never drift out of sync), bump `version`.
New table: `documents` (title, document_type, status, workspace_id, version, spec JSON, formats_generated JSON).
No new database root/config for storage: documents share the website workspace root and `WorkspaceManager`, just under
a `documents/` category subfolder instead of `websites/`.

Status: Phases 1-5 done. XLSX, PPTX and image tools remain honest placeholders (Phases 6-8).


## Phase 6: Excel Agent
`schemas/excel.py` : `ExcelSpecification` (title, sheets, formulas as plain strings, formatting, tables, charts) is the
single source of truth the renderer consumes - generation never depends on the LLM at render time. `WorksheetSpec` covers
headers/rows, column widths, number formats, freeze panes, auto-filter, merged ranges, an `ExcelTableSpec` and a list of
`ExcelChartSpec` (bar/line/pie).
`services/excel_generator.py` : real openpyxl generation - a genuine `Table` object, genuine `BarChart`/`LineChart`/`PieChart`
objects (never a chart image), real formula strings. Runtime-configurable limits (sheets/rows/columns/cells) are actually
enforced here from settings, not just as static Pydantic bounds (a gap Phase 5's document limits had and Phase 6 closes).
**Formula safety:** cell values starting with "=" go through `validate_formula()` before ever reaching openpyxl: a fixed
allow-list of ordinary calculation/lookup/text/date functions (`ALLOWED_FUNCTIONS`), a length cap, and a reject on `[`/`|`
outside string literals (blocks external-workbook references and DDE-style formulas). openpyxl never evaluates formulas
regardless, so nothing executes on the server either way - this is about what a person's Excel client would later open safely.
`services/excel_validator.py` : the workbook must actually open with openpyxl; every expected sheet, its headers, and any
requested table/chart must genuinely be present - never "the file exists" alone.
`agents/excel_agent.py` : derives an `ExcelSpecification` via the existing `LLMProvider.structured()` mechanism (tool names
`submit_excel_specification`/`submit_excel_edit`, distinct from Website's and Document's, avoiding the naming collision
Phase 5 had to clean up), renders + validates (LLM-free, deterministic), and edits via a full replacement specification.
`tools/excel_tool.py` : registered for the `xlsx` kind, dispatching create vs. edit through the existing Phase 4
`project_state` mechanism (`project_state["excel"]`), exactly like Website and Document. `pin_filename()` keeps a workbook's
`.xlsx` filename stable across edits even when the title changes, so an edit never orphans the previous file in the workspace.
New table: `excel_workbooks` (title, status, workspace_id, version, spec JSON, sheet_names JSON) - same denormalized-title
pattern as `documents`, with the sync bug from Phase 5 fixed from the start this time (`update_content()` takes `title`).
Documents/websites/Excel workbooks all coexist correctly within one orchestrator run and one project's state, each keyed
under its own `project_state` key (`website`, `document`, `excel`).

Status: Phases 1-6 done. PowerPoint and image tools remain honest placeholders (Phases 7-8).


## Phase 7: PowerPoint Agent
`schemas/pptx.py` : `PresentationSpecification` (title, theme, slides) is the single source of truth the renderer
consumes. Each `SlideSpec` carries a `layout` (title, title_content, section, two_content, comparison, image_text,
table, chart, timeline, process, diagram, quote, summary, closing) and only the content fields that layout needs are
required (enforced by a validator) - a `table` layout needs `table`, a `chart` layout needs `chart`, etc.
`services/pptx_generator.py` : real python-pptx generation. Every slide is built from the BLANK layout with explicit
shapes/textboxes rather than the bundled template's placeholder indices - this environment cannot render-test
python-pptx, so deterministic, code-reviewable positioning was chosen over relying on unverified placeholder layout
assumptions. Six theme color palettes (professional/academic/minimal/modern/corporate/dark) applied as background
fill + text colors. Tables are genuine `add_table()` objects; charts are genuine `add_chart()` objects (bar/column/
line/pie via `CategoryChartData`), never images; process/timeline/diagram layouts use real `MSO_SHAPE` rectangles
and arrows; speaker notes use the real `notes_slide` API. 16:9 widescreen (13.333 x 7.5in).
`services/pptx_validator.py` : reopens the file with python-pptx, checks the actual slide count, and that any slide
requiring a table/chart/title genuinely has one - never "the file exists" alone.
`agents/pptx_agent.py` : derives a `PresentationSpecification` via the existing `LLMProvider.structured()` mechanism
(tool names `submit_pptx_specification`/`submit_pptx_edit`, distinct from Website/Document/Excel's own), renders +
validates (LLM-free, deterministic), edits via a full replacement specification.
`tools/pptx_tool.py` : registered for the `pptx` kind, dispatching create vs. edit through `project_state["pptx"]`,
exactly like Website/Document/Excel. `pin_filename()` keeps the `.pptx` filename stable across edits (same pattern
introduced for Excel in Phase 6).
New table: `presentations` (title, status, workspace_id, version, slide_count, spec JSON). A real, chained Alembic
migration (`a1f3c9d20b77`, `down_revision = '56de75b80ba1'`) is included this phase, now that the actual Phase 6
revision id is known - earlier phases could only give migration *instructions* since the real chain wasn't visible.
Website, Document, Excel and PowerPoint agents all coexist within one orchestrator run, each keyed under its own
`project_state` key (`website`, `document`, `excel`, `pptx`) - covered by a 4-agent coexistence regression test.

## chat_repo.py: required `from __future__ import annotations`
`MessageRepository` defines `list()` before `recent()`, and both annotate their return type as `list[Message]`.
Without deferred annotation evaluation, evaluating `recent()`'s return annotation resolves the name `list` against
the class namespace - where, by that point, `list` is already bound to the `list()` **method** (a function object)
rather than the builtin type - raising `TypeError: 'function' object is not subscriptable` at import time. The fix,
`from __future__ import annotations` as the first line of the module, makes all annotations lazy strings so they are
never eagerly evaluated this way. This must never be reverted; `test_chat_repo_import.py` is a permanent regression
guard for it.

Status: Phases 1-7 done. Image tools remain an honest placeholder (Phase 8).


## Phase 8: Image Agent
Architecturally different from Website/Document/Excel/PowerPoint: there is no deterministic local renderer for
pixels, so the LLM is used ONLY to produce an `ImageSpecification` (prompt, size, operation) - the actual pixels
always come from a real `ImageProvider` call (Phase 8 spec: "Do not use the LLM as a fake image generator").
`services/image_provider.py` : `ImageProvider` ABC (`generate`/`edit`, `variation` defaulting to a clear
`NotSupportedError` rather than faking it), mirroring `app/providers` (the LLM provider layer) closely enough to
reuse its `ProviderError` type directly, so the tool/API layers catch one consistent provider-failure shape
regardless of which kind of provider failed. `OpenAIImageProvider` calls OpenAI's Images API directly over HTTP
(no SDK), with the same retry/timeout/error-normalisation pattern as `AnthropicProvider`. `build_image_provider()`
mirrors `build_provider()`'s shape exactly (a structured `PROVIDER_NOT_CONFIGURED` error, never a silent None).
`services/image_validator.py` : Pillow-based structural validation - the actual decoded format (never the filename
extension) must be PNG/JPEG/WEBP, dimensions and file size are checked against configured limits, and a lightweight
pixel-count pre-check guards against decompression bombs before a full decode is attempted.
`agents/image_agent.py` : derives an `ImageSpecification` via the existing `LLMProvider.structured()` mechanism
(tool names `submit_image_specification`/`submit_image_edit`), then calls the real `ImageProvider` and validates
every returned image before writing any of them - an invalid image from the provider is never silently accepted.
`tools/image_tool.py` : registered for kinds `image_generate`, `image_edit` and `logo` (one tool, multiple kinds,
same pattern as `DocumentTool`). Unlike the other four agents, an "edit" here genuinely needs the PREVIOUS image's
bytes as real input to a real edit call, and - per the Phase 8 spec - edits are VERSIONED: each edit's new file is
added to `last_result.filenames` alongside every prior one, never overwriting history, while `ImageAsset.version`
increments. Dispatch via the existing `project_state["image"]` mechanism, same as the other four agents.
New table: `image_assets` (operation, prompt, workspace_id, version, width, height, format, spec JSON). A real,
chained migration (`c7e4b1a9f302`, `down_revision = 'a1f3c9d20b77'`) is included.
All five content agents (Website, Document, Excel, PowerPoint, Image) coexist within one orchestrator run, each
keyed under its own `project_state` slot - covered by a 5-agent coexistence regression test (the explicit Phase 8
requirement: Website + Document + Excel + PowerPoint + Image tasks in a single orchestrator run).

Status: Phases 1-8 done. `image_analyze` (vision/image-understanding) remains an honest, unimplemented placeholder -
Phase 8's scope was explicitly generate/edit/variation only, not image understanding.
