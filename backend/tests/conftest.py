import os

os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"
# The test suite must never depend on, or accidentally reach, a real LLM provider - regardless of whatever a
# developer's local .env happens to contain for manual/real end-to-end testing. Every test that needs a provider
# gets one via app.dependency_overrides[get_provider] (see tests/helpers.py's make_claude). Forcing these empty
# here, before any Settings() is ever constructed, guarantees get_provider() falls back to a structured
# PROVIDER_NOT_CONFIGURED error rather than a real network call whenever a test forgets to override it.
os.environ["LLM_PROVIDER"] = ""
os.environ["LLM_API_KEY"] = ""

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.session import get_session, get_session_factory
from app.api import deps as _deps
from app import models as _models  # noqa: F401  (registers tables; must not rebind the name `app`)
from app.main import app


@pytest.fixture(autouse=True)
def _reset_provider_singleton():
    """app.api.deps.get_provider() caches one LLMProvider for the whole process. Reset it around every test so a
    provider built (or, in principle, real-network-configured) by one test can never leak into another."""
    _deps._provider = None
    yield
    _deps._provider = None


@pytest.fixture
async def db_factory():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", poolclass=StaticPool)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


@pytest.fixture
async def client(db_factory):
    async def _session():
        async with db_factory() as s:
            yield s

    app.dependency_overrides[get_session] = _session
    app.dependency_overrides[get_session_factory] = lambda: db_factory
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c
    app.dependency_overrides.clear()
