# API (Phase 2)

All errors: `{"success": false, "error_code": "...", "message": "...", "retryable": bool}`.

| Method | Path | Notes |
|---|---|---|
| GET | /api/health | status, database, llm_configured, llm_provider (never keys) |
| POST/GET/DELETE | /api/projects[/{id}] | project CRUD |
| POST | /api/chat | `{project_id, conversation_id?, message}` -> `{conversation_id, message, analysis}` |
| POST | /api/chat/stream | same body; SSE events below |
| GET | /api/projects/{id}/conversations | list |
| GET | /api/tools | registered tools, structured input schema, `available` flag |
| GET | /api/projects/{id}/tasks | persisted tasks with status and result |
| GET | /api/conversations/{id}/messages | ordered messages (assistant `meta.analysis` holds the plan) |

SSE events: `conversation`, `status` (short progress text), `analysis` (RequestAnalysis), `token`, `done`, or `error`.
Error codes: PROVIDER_NOT_CONFIGURED (503), PROVIDER_AUTH, PROVIDER_RATE_LIMITED (429), PROVIDER_TIMEOUT (504),
PROVIDER_UNAVAILABLE, PROVIDER_BAD_REQUEST, PROVIDER_INVALID_RESPONSE, STRUCTURED_OUTPUT_INVALID, NOT_FOUND, VALIDATION_ERROR.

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
