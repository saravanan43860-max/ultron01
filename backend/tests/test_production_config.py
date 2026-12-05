import pytest
from fastapi import Response

from app.api.routes import health
from app.core.config import Settings, get_settings, validate_production_settings


def _production_settings(**overrides) -> Settings:
    values = {
        "app_env": "production",
        "api_admin_key": "test-admin-key-that-is-long-enough-123",
        "cors_origins": ["https://app.example.com"],
        "database_url": "postgresql+asyncpg://user:password@db.example.com/ultron",
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)


def test_production_configuration_accepts_explicit_secure_settings():
    validate_production_settings(_production_settings())


def test_production_startup_rejects_missing_admin_key(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("API_ADMIN_KEY", "")
    monkeypatch.setenv("CORS_ORIGINS", '["https://app.example.com"]')
    monkeypatch.setenv(
        "DATABASE_URL", "postgresql+asyncpg://user:password@db.example.com/ultron"
    )
    get_settings.cache_clear()
    try:
        with pytest.raises(RuntimeError, match="API_ADMIN_KEY"):
            get_settings()
    finally:
        get_settings.cache_clear()


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"api_admin_key": "short"}, "API_ADMIN_KEY"),
        ({"cors_origins": ["http://app.example.com"]}, "HTTPS"),
        ({"cors_origins": ["https://localhost:3000"]}, "HTTPS"),
        ({"cors_origins": ["*"]}, "HTTPS"),
        ({"database_url": "sqlite+aiosqlite:///./ultron.db"}, r"postgresql\+asyncpg"),
    ],
)
def test_production_configuration_rejects_unsafe_values(overrides, message):
    with pytest.raises(RuntimeError, match=message):
        validate_production_settings(_production_settings(**overrides))


def test_production_configuration_requires_explicit_cors_origins():
    settings = Settings(
        _env_file=None,
        app_env="production",
        api_admin_key="test-admin-key-that-is-long-enough-123",
        database_url="postgresql+asyncpg://user:password@db.example.com/ultron",
    )
    with pytest.raises(RuntimeError, match="CORS_ORIGINS"):
        validate_production_settings(settings)


async def test_health_check_returns_unavailable_when_database_fails(monkeypatch):
    class BrokenConnection:
        async def __aenter__(self):
            raise OSError("database unavailable")

    class BrokenEngine:
        def connect(self):
            return BrokenConnection()

    monkeypatch.setattr(health, "get_engine", lambda: BrokenEngine())
    response = Response()

    result = await health.health(response)

    assert response.status_code == 503
    assert result["status"] == "degraded"
    assert result["database"] is False
