# API (Phase 2)

All errors: `{"success": false, "error_code": "...", "message": "...", "retryable": bool}`.

| Method | Path | Notes |
|---|---|---|
| GET | /api/health | status, database, llm_configured, llm_provider (never keys) |
| POST/GET/DELETE | /api/projects[/{id}] | project CRUD; production list/admin operations require `API_ADMIN_KEY` |
| POST | /api/chat | `{project_id, conversation_id?, message}` -> `{conversation_id, message, analysis}` |
| POST | /api/chat/stream | same body; SSE events below |
| GET | /api/projects/{id}/conversations | list |
| GET | /api/tools | registered tools, structured input schema, `available` flag |
| GET | /api/projects/{id}/tasks | persisted tasks with status and result |
| GET | /api/conversations/{id}/messages | ordered messages (assistant `meta.analysis` holds the plan) |
| GET/PUT | /api/projects/{id}/context | Read or replace the project's bounded, JSON-only context object |
| GET/POST | /api/projects/{id}/memories[?conversation_id={id}] | List project/conversation memories or create one |
| GET/PATCH/DELETE | /api/projects/{id}/memories/{memory_id} | Read, update, or delete a project-scoped memory |
| GET | /api/projects/{id}/memories/relevant?query={text}[&conversation_id={id}&limit={n}] | Deterministically retrieve bounded, ranked memories |
| GET/POST | /api/projects/{id}/conversations/{conversation_id}/summary | Read the stored summary or summarize changed conversation messages |
| GET/POST | /api/projects/{id}/artifacts[/{artifact_id}] | List/register project artifacts or read one |
| POST | /api/projects/{id}/artifacts/{artifact_id}/versions | Register a new artifact version |
| GET | /api/projects/{id}/artifacts/{artifact_id}/versions | List versions |
| GET | /api/projects/{id}/artifacts/{artifact_id}/versions/latest | Get latest version |
| GET | /api/projects/{id}/artifacts/{artifact_id}/versions/{version_id} | Get one version, scoped to its project and artifact |

SSE events: `conversation`, `status` (short progress text), `analysis` (RequestAnalysis), `token`, `done`, or `error`.
Error codes: PROVIDER_NOT_CONFIGURED (503), PROVIDER_AUTH, PROVIDER_RATE_LIMITED (429), PROVIDER_TIMEOUT (504),
PROVIDER_UNAVAILABLE, PROVIDER_BAD_REQUEST, PROVIDER_INVALID_RESPONSE, STRUCTURED_OUTPUT_INVALID, NOT_FOUND, VALIDATION_ERROR.

## Production project access (Phase 9E)
When `APP_ENV=production`, project-scoped APIs require `Authorization: Bearer <token>`.
Project creation returns a one-time `access_token`; store it securely. Only its SHA-256 hash
is stored. Project creation and listing require the administrator key in production; the
administrator can issue a replacement using
`POST /api/projects/{id}/access-token` with `Authorization: Bearer <API_ADMIN_KEY>`.
Existing projects without a token require administrator access to rotate one. The project
list endpoint is administrator-only. Configure `API_ADMIN_KEY` through a secret manager or
environment variable; production startup fails closed for protected access if it is absent.
Development mode preserves the existing unauthenticated behavior.

## Browser project sessions (v1 Stage 4)
`POST /api/auth/session` accepts `{project_id, access_token}` and exchanges the project token for an opaque,
eight-hour server-side session. In production, the request must include an `Origin` matching configured
`CORS_ORIGINS`. The response sets `ultron_project_session` as an `HttpOnly`, `Secure`, `SameSite=Strict` cookie
scoped to `/api`; it returns project identity and session expiry, never the submitted token or session secret.
`GET /api/auth/session` returns the active session's project. `DELETE /api/auth/session` revokes the session and
clears the cookie; unsafe cookie-authenticated requests require an allowed Origin. Session values are stored only
as hashes and are bound to the project's current access-token hash, so rotating the project token invalidates its
browser sessions. Migration `f3c8b19d6a24` adds the server-side session table after `e1b7a4c93d20`.
Expired sessions return `SESSION_EXPIRED`.

Browser sessions do not grant administrator access. Project creation/listing and token rotation remain
administrator-only in production and must be performed by a trusted operational client. The current frontend sign-in
requires the project ID and its access token; it does not expose or request `API_ADMIN_KEY`. Only one project session
is active per browser cookie at a time; use “Switch project / sign out” to change projects. The frontend can list
the active project's conversations and artifacts, resume selected conversations, and request latest artifact-version
metadata. It does not create projects or register files/artifacts; those remain trusted provisioning/agent operations.

## Project context and memory (Phase 9A)
Project context is an explicit JSON object stored under `Project.state["context"]`; it is limited to 65,536 encoded
UTF-8 bytes and cannot contain non-JSON values. Existing internal project-state entries are preserved when context
is replaced. Memory rows are project-scoped and have a controlled `memory_type` (`user_preference`, `project_context`,
`decision`, `fact`, or `instruction`), content, optional conversation association, JSON metadata, optional importance,
and timestamps. Content and metadata are bounded; a conversation association must belong to the same project.
Cross-project memory IDs return `NOT_FOUND`.

Memory retrieval is limited to project memories and memories attached to the requested conversation. Ranking combines
text overlap, importance, and recency; the configured default limit is `MEMORY_RETRIEVAL_LIMIT` (default 8, hard maximum
20), and at most 200 candidates are considered. Chat adds relevant memories and the current conversation summary to
provider system context through the Phase 9D context builder, with a 10,000-character reference-context bound.

Conversation summaries use the configured LLM provider and are stored under project JSON state, bounded to 4,000
characters per summary and generated only when the conversation has changed. Empty conversations do not invoke the
provider, short conversations are summarized normally, and long inputs are capped to 200 messages and 24,000
characters. Summaries are not generated automatically during chat.

Vector/embedding retrieval is NOT implemented. Phase 9B does not add a database migration; it reuses bounded project
JSON state for summary storage. Phase 9C adds the advanced workspace/artifact registry (migration
`d3a9c6f10b42`). Phase 9D now assembles existing project context, memory, summary, and relevant artifact metadata into
the chat/orchestrator flow.

## Artifacts and versions (Phase 9C)
Artifact types are restricted to `pdf`, `docx`, `xlsx`, `pptx`, `image`, and `website`. Artifact and version metadata
must be JSON objects no larger than 16,384 encoded bytes. Locations are relative to each artifact's isolated workspace;
absolute paths, drive paths, traversal segments, unsafe filenames, and symbolic-link path components are rejected. Registering an artifact records
metadata and a logical relative location; it does not upload, copy, or serve files. Each artifact is created with version
1. New versions receive an increasing positive version number and are addressable only under their owning artifact and
project.

## Unified chat/orchestrator context (Phase 9D)
No chat route or response shape changed. Before request analysis, the existing chat service validates project and
conversation ownership and assembles explicit project context, relevant Phase 9B memories, only the current
conversation's existing summary, relevant Phase 9C artifact metadata, and the current user message. Retrieval is
bounded (memory limit follows `MEMORY_RETRIEVAL_LIMIT`; artifact candidates are capped at 200 and context artifacts at
8), deterministic, project/conversation isolated, and deduplicated. The formatted reference context is capped at
10,000 characters and is added to the existing analysis and reply prompts. The current user message stays in normal
chat history and is separately present in tool context; it is not duplicated in formatted prompt context.

The existing orchestrator receives the assembled, JSON-safe data in
`ToolContext.project_state["phase9d_context"]`, without changing the orchestrator or tool interface. Artifact details
are registry metadata and logical locations only; the context builder does not open or execute files. Conversation
summaries for other conversations are excluded from generic project-state prompt serialization. Empty memory,
summary, artifact, or explicit project context adds no corresponding prompt entries. No automatic memory creation or
summary regeneration is performed. No Phase 9D migration was required. Vector/embedding retrieval remains NOT
implemented; Phase 9E is out of scope.

## RequestAnalysis (input to the Phase 3 orchestrator)
`intent` (chat|create|modify|analyze|research|clarify), `summary`, `tasks[]` {id, kind, title, requirements[], parameters{}, depends_on[]},
`needs_clarification`, `clarification_question`, `project_type_hint`.
Task kinds: website, code_generate, code_modify, code_debug, pdf, docx, xlsx, pptx, image_analyze, image_generate, image_edit, logo, research.

## Execution events (Phase 3)
After `analysis`, when the request has tasks and needs no clarification, the stream also emits:
`plan` {run_id, steps[]}, `task_started` {id, tool}, `task_retrying` {id, attempt, message}, `task_finished` {id, status, attempts, summary,
message, error_code, retryable}, `run_completed` {run_id, total, succeeded, failed, unavailable, skipped, tasks[]}.
Task status: pending | running | succeeded | failed | unavailable | skipped. `POST /api/chat` returns the same summary as `execution`.


## Websites (Phase 4)
| Method | Path | Notes |
|---|---|---|
| GET | /api/projects/{id}/websites | list, each with live file listing |
| GET | /api/projects/{id}/websites/{website_id} | one website + files |
| POST | /api/projects/{id}/websites/{website_id}/validate | re-run validation, no regeneration |
| POST | /api/projects/{id}/websites/{website_id}/edit | direct edit (chat-driven edits go through /api/chat instead) |
| GET | /api/projects/{id}/websites/{website_id}/export | packages the workspace into a ZIP; `success:false` if nothing to export |
| GET | /api/projects/{id}/websites/{website_id}/preview | `{status: ready\|unavailable, preview_url}` — never a fake URL |
| GET | /api/projects/{id}/websites/{website_id}/preview/{path} | serves one file; static sites only, path-checked |

Websites are created only through chat (a `website`-kind task), so there is no `POST /websites` — this follows Phase 3's rule
that the orchestrator/tool registry is the single execution path, not a second parallel one.
Security: every workspace path is validated against traversal (`../`, absolute paths, drive letters all rejected); file count
and size are capped (`WEBSITE_MAX_FILES`, `WEBSITE_MAX_FILE_SIZE`); builds run a fixed command list with a hard timeout, never
a shell string; the fix-loop is capped at `WEBSITE_MAX_FIX_ATTEMPTS`.


## Documents (Phase 5)
| Method | Path | Notes |
|---|---|---|
| GET | /api/projects/{id}/documents | list, each with live file listing and generated formats |
| GET | /api/projects/{id}/documents/{document_id} | one document: status, version, formats, files |
| POST | /api/projects/{id}/documents/{document_id}/validate | re-validates every currently-generated format |
| POST | /api/projects/{id}/documents/{document_id}/edit | direct edit (chat-driven edits go through /api/chat instead) |
| GET | /api/projects/{id}/documents/{document_id}/export/{format} | downloads the real PDF/DOCX bytes; 400 UNSUPPORTED_FORMAT if that format was never generated |

Documents are created only through chat (a `pdf`- or `docx`-kind task), matching Phase 4's rule that the orchestrator/tool
registry is the single execution path. A "create both PDF and DOCX" request becomes two tasks (one per kind) that resolve
to the same document with two files, not two documents.
Security: same workspace traversal/size/count protections as Phase 4, applied to a `documents/` category folder; PDF/DOCX
are validated structurally (not just "the file exists") before a document is ever marked `ready`.


## Excel (Phase 6)
| Method | Path | Notes |
|---|---|---|
| GET | /api/projects/{id}/excels | list, each with live file listing and sheet names |
| GET | /api/projects/{id}/excels/{excel_id} | one workbook: status, version, sheet names, files |
| POST | /api/projects/{id}/excels/{excel_id}/validate | re-validates against the stored specification |
| POST | /api/projects/{id}/excels/{excel_id}/edit | direct edit (chat-driven edits go through /api/chat instead) |
| GET | /api/projects/{id}/excels/{excel_id}/export | downloads the real .xlsx bytes |

Workbooks are created only through chat (an `xlsx`-kind task), matching the Website/Document convention that the
orchestrator/tool registry is the single execution path. Formulas are real Excel formula strings (e.g. `=SUM(B2:B10)`),
restricted to a fixed allow-list of functions; charts and tables are real openpyxl objects, never images.


## PowerPoint (Phase 7)
| Method | Path | Notes |
|---|---|---|
| GET | /api/projects/{id}/ppts | list, each with live file listing and slide count |
| GET | /api/projects/{id}/ppts/{ppt_id} | one presentation: status, version, slide count, files |
| POST | /api/projects/{id}/ppts/{ppt_id}/validate | re-validates against the stored specification |
| POST | /api/projects/{id}/ppts/{ppt_id}/edit | direct edit (chat-driven edits go through /api/chat instead) |
| GET | /api/projects/{id}/ppts/{ppt_id}/export | downloads the real .pptx bytes |

Presentations are created only through chat (a `pptx`-kind task), matching the Website/Document/Excel convention
that the orchestrator/tool registry is the single execution path. Tables and charts are real python-pptx objects,
never images; speaker notes use the real notes-slide API.


## Images (Phase 8)
| Method | Path | Notes |
|---|---|---|
| GET | /api/projects/{id}/images | list, each with live file listing, dimensions and format |
| GET | /api/projects/{id}/images/{image_id} | one image asset: operation, status, version, files |
| POST | /api/projects/{id}/images/{image_id}/validate | re-validates every current file, no regeneration |
| POST | /api/projects/{id}/images/{image_id}/edit | direct edit (chat-driven edits go through /api/chat instead) |
| GET | /api/projects/{id}/images/{image_id}/export | downloads the most recently generated file |
| GET | /api/projects/{id}/images/{image_id}/export/{filename} | downloads one specific file (useful with multiple variations) |

Images are created only through chat (`image_generate`, `image_edit` or `logo`-kind tasks), matching the other four
agents' convention. Edits are versioned: every edit's file is kept alongside every prior one rather than overwriting
history. Generation and editing require `IMAGE_PROVIDER`/`IMAGE_API_KEY` to be configured server-side; without them,
every image request returns a structured `IMAGE_PROVIDER_NOT_CONFIGURED` error rather than a fake result.
