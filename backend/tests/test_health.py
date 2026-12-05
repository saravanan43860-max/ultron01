import asyncio

from fastapi import Response

from app.api.routes import health


async def test_health_reports_503_when_database_connection_fails(monkeypatch):
    class FailedEngine:
        def connect(self):
            raise OSError("connection unavailable")

    monkeypatch.setattr(health, "get_engine", lambda: FailedEngine())
    response = Response()

    payload = await health.health(response)

    assert response.status_code == 503
    assert payload["status"] == "degraded"
    assert payload["database"] is False


async def test_health_times_out_database_probe(monkeypatch):
    class SlowConnection:
        async def __aenter__(self):
            await asyncio.sleep(health.DATABASE_HEALTH_TIMEOUT_SECONDS + 0.1)
            return self

        async def __aexit__(self, *_args):
            return None

        async def execute(self, _statement):
            return None

    class SlowEngine:
        def connect(self):
            return SlowConnection()

    monkeypatch.setattr(health, "get_engine", lambda: SlowEngine())
    response = Response()

    payload = await health.health(response)

    assert response.status_code == 503
    assert payload["status"] == "degraded"
    assert payload["database"] is False
