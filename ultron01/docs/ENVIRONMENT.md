# Environment variables
See `.env.example`. Provider setup:
- **claude**: `LLM_PROVIDER=claude`, `LLM_API_KEY=...` (model defaults to `claude-sonnet-5`; override with `LLM_MODEL`).
- **openai / groq**: set `LLM_PROVIDER`, `LLM_API_KEY` and `LLM_MODEL` (required).
- **ollama**: `LLM_PROVIDER=ollama`, `LLM_MODEL=<pulled model>`; no key. Use `LLM_BASE_URL` for a non-local host. The model must support tool calling for reliable structured output.
Keys are read only by the backend and are never returned by any endpoint.


## Image provider (Phase 8)
Supported `IMAGE_PROVIDER` value: `openai`. Requires `IMAGE_API_KEY`; `IMAGE_MODEL` defaults to `gpt-image-1`.
`IMAGE_BASE_URL` can point at a proxy. See `.env.example` for the full set of limits (`IMAGE_MAX_WIDTH`,
`IMAGE_MAX_HEIGHT`, `IMAGE_MAX_FILE_SIZE_MB`, `IMAGE_MAX_COUNT`, `IMAGE_MAX_PROMPT_LENGTH`). Without these set,
image generation/editing returns a structured error rather than failing silently or faking a result.
