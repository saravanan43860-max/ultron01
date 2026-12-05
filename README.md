# ULTRON_01 — "Tell it what you need. It builds it."

## Run with Docker
    cp .env.example .env
    docker compose up -d db
    docker compose run --rm backend alembic upgrade head
    docker compose up --build      # UI :3000, API :8000

## Run locally
    # backend
    cd backend && python -m venv .venv && .venv\Scripts\activate
    pip install -r requirements.txt
    python -m alembic upgrade head
    uvicorn app.main:app --reload
    pytest
    # frontend
    cd frontend && npm install && npm run dev

Without DATABASE_URL set, the backend uses a local SQLite file for development. Production uses PostgreSQL (pgvector).
See docs/ARCHITECTURE.md. Set LLM_PROVIDER / LLM_API_KEY (see docs/ENVIRONMENT.md) to enable chat. Progress: Phases 1-8 complete. A real, chained migration for the new `image_assets` table is included (`c7e4b1a9f302`), so just run `python -m alembic upgrade head`. Also run `pip install -r requirements.txt` to pick up python-pptx and Pillow. Set `IMAGE_PROVIDER`/`IMAGE_API_KEY` (see docs/ENVIRONMENT.md) to enable image generation. **Do not remove `from __future__ import annotations` from `app/repositories/chat_repo.py`** - see docs/ARCHITECTURE.md for why it is required.

For production configuration and deployment preparation, see [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md). In production, project provisioning requires an administrator client; the browser signs in with a project ID and its one-time project access token.

For pinned Python/npm dependencies, lock update commands, and clean image builds, see the dependency section in [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).
