# Environment variables
See `.env.example`. Provider setup:
- **claude**: `LLM_PROVIDER=claude`, `LLM_API_KEY=...` (model defaults to `claude-sonnet-5`; override with `LLM_MODEL`).
- **openai / groq**: set `LLM_PROVIDER`, `LLM_API_KEY` and `LLM_MODEL` (required).
- **ollama**: `LLM_PROVIDER=ollama`, `LLM_MODEL=<pulled model>`; no key. Use `LLM_BASE_URL` for a non-local host. The model must support tool calling for reliable structured output.
Keys are read only by the backend and are never returned by any endpoint.

## Production access and browser sessions
Set `APP_ENV=production`, `API_ADMIN_KEY` (at least 32 characters), explicit HTTPS `CORS_ORIGINS` as a JSON array,
and an async PostgreSQL `DATABASE_URL` using `postgresql+asyncpg`. Browser sessions require migration head
`f3c8b19d6a24`. See [DEPLOYMENT.md](./DEPLOYMENT.md) for Compose setup, migration commands, persistence, and smoke
tests. Never place `API_ADMIN_KEY`, provider keys, or database
credentials in frontend variables or source control. `.env.example` contains placeholders only.

Project creation and project listing are administrator-only in production. A trusted provisioning client must
create projects and securely deliver each one-time project token. The browser exchanges that token for a short-lived
HttpOnly session cookie; it does not persist the long-lived token in localStorage. Rotating a project token invalidates
its browser sessions. Administrator provisioning is intentionally separate from normal project sign-in.

## Image provider (Phase 8)
Supported `IMAGE_PROVIDER` value: `openai`. Requires `IMAGE_API_KEY`; `IMAGE_MODEL` defaults to `gpt-image-1`.
`IMAGE_BASE_URL` can point at a proxy. See `.env.example` for the full set of limits (`IMAGE_MAX_WIDTH`,
`IMAGE_MAX_HEIGHT`, `IMAGE_MAX_FILE_SIZE_MB`, `IMAGE_MAX_COUNT`, `IMAGE_MAX_PROMPT_LENGTH`). Without these set,
image generation/editing returns a structured error rather than failing silently or faking a result.
