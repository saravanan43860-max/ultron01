import asyncio
import logging

from fastapi import APIRouter, Response
from sqlalchemy import text

from app.core.config import get_settings
from app.db.session import get_engine

router = APIRouter(tags=["system"])
logger = logging.getLogger(__name__)
DATABASE_HEALTH_TIMEOUT_SECONDS = 2


@router.get("/health")
async def health(response: Response) -> dict:
    s = get_settings()
    db_ok = True
    try:
        async with asyncio.timeout(DATABASE_HEALTH_TIMEOUT_SECONDS):
            async with get_engine().connect() as conn:
                await conn.execute(text("SELECT 1"))
    except Exception:
        db_ok = False
        logger.warning("Database readiness check failed.")
    if not db_ok:
        response.status_code = 503
    return {
        "status": "ok" if db_ok else "degraded",
        "database": db_ok,
        "llm_configured": s.llm_configured,
        "llm_provider": s.llm_provider or None,
        "env": s.app_env,
    }
