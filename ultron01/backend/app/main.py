from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.deps import close_provider
from app.api.routes import chat, documents, execution, excels, health, images, ppts, projects, websites
from app.core.config import get_settings
from app.core.errors import register_error_handlers
from app.core.logging import configure_logging


@asynccontextmanager
async def lifespan(_: FastAPI):
    yield
    await close_provider()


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
    app.include_router(projects.router, prefix="/api")
    app.include_router(chat.router, prefix="/api")
    app.include_router(execution.router, prefix="/api")
    app.include_router(websites.router, prefix="/api")
    app.include_router(documents.router, prefix="/api")
    app.include_router(excels.router, prefix="/api")
    app.include_router(ppts.router, prefix="/api")
    app.include_router(images.router, prefix="/api")
    return app


app = create_app()
