from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.deps import close_provider
from app.api.security import require_project_access
from app.api.routes import artifacts, auth, chat, documents, execution, excels, health, images, memories, ppts, projects, websites
from app.core.config import get_settings
from app.core.errors import register_error_handlers
from app.core.logging import configure_logging
from app.db.session import close_engine


@asynccontextmanager
async def lifespan(_: FastAPI):
    try:
        yield
    finally:
        try:
            await close_provider()
        finally:
            await close_engine()


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)
    app = FastAPI(title="ULTRON_01", version="0.8.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    register_error_handlers(app)
    app.include_router(health.router, prefix="/api")
    app.include_router(auth.router, prefix="/api")
    app.include_router(projects.router, prefix="/api", dependencies=[Depends(require_project_access)])
    app.include_router(chat.router, prefix="/api", dependencies=[Depends(require_project_access)])
    project_access = [Depends(require_project_access)]
    app.include_router(execution.router, prefix="/api", dependencies=project_access)
    app.include_router(websites.router, prefix="/api", dependencies=project_access)
    app.include_router(documents.router, prefix="/api", dependencies=project_access)
    app.include_router(excels.router, prefix="/api", dependencies=project_access)
    app.include_router(ppts.router, prefix="/api", dependencies=project_access)
    app.include_router(images.router, prefix="/api", dependencies=project_access)
    app.include_router(memories.router, prefix="/api", dependencies=project_access)
    app.include_router(artifacts.router, prefix="/api", dependencies=project_access)
    return app


app = create_app()
