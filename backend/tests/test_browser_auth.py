from datetime import datetime, timedelta, timezone

import pytest

from app.api import security
from app.api.routes import auth, chat
from app.core.config import Settings
from app.repositories.project_session_repo import ProjectSessionRepository
from app.api.security import hash_access_key

ORIGIN = "https://app.example.com"
ADMIN_KEY = "test-admin-key-that-is-long-enough-123"


@pytest.fixture
def production_auth(monkeypatch):
    settings = Settings(
        _env_file=None,
        app_env="production",
        api_admin_key=ADMIN_KEY,
        cors_origins=[ORIGIN],
        database_url="postgresql+asyncpg://user:password@db.example.com/ultron",
    )
    monkeypatch.setattr(security, "get_settings", lambda: settings)
    monkeypatch.setattr(auth, "get_settings", lambda: settings)
    monkeypatch.setattr(chat, "get_settings", lambda: settings)
    return settings


def admin_headers():
    return {"Authorization": f"Bearer {ADMIN_KEY}"}


def project_headers(token: str):
    return {"Authorization": f"Bearer {token}"}


async def provision_project(client):
    response = await client.post(
        "/api/projects",
        json={"name": "Private project"},
        headers=admin_headers(),
    )
    assert response.status_code == 201
    return response.json()


async def test_session_login_cookie_auth_and_project_isolation(client, production_auth):
    assert production_auth.production_auth_enabled
    first = await provision_project(client)
    second = await provision_project(client)

    denied_provisioning = await client.post("/api/projects", json={"name": "Anonymous"})
    assert denied_provisioning.status_code == 401

    invalid = await client.post(
        "/api/auth/session",
        json={"project_id": first["id"], "access_token": second["access_token"]},
        headers={"Origin": ORIGIN},
    )
    assert invalid.status_code == 401
    assert invalid.json()["error_code"] == "AUTHENTICATION_REQUIRED"
    assert "set-cookie" not in invalid.headers

    login = await client.post(
        "/api/auth/session",
        json={"project_id": first["id"], "access_token": first["access_token"]},
        headers={"Origin": ORIGIN},
    )
    assert login.status_code == 200
    assert first["access_token"] not in login.text
    cookie = client.cookies.get(security.PROJECT_SESSION_COOKIE)
    assert cookie is not None
    assert cookie != first["access_token"]
    assert cookie not in login.text
    set_cookie = login.headers["set-cookie"].lower()
    assert "httponly" in set_cookie
    assert "secure" in set_cookie
    assert "samesite=strict" in set_cookie
    client.base_url = "https://test"

    current = await client.get("/api/auth/session")
    assert current.status_code == 200
    assert current.json()["project"]["id"] == first["id"]

    own_project = await client.get(f"/api/projects/{first['id']}")
    assert own_project.status_code == 200
    own_artifacts = await client.get(f"/api/projects/{first['id']}/artifacts")
    assert own_artifacts.status_code == 200
    foreign_project = await client.get(f"/api/projects/{second['id']}")
    assert foreign_project.status_code == 401
    foreign_artifacts = await client.get(f"/api/projects/{second['id']}/artifacts")
    assert foreign_artifacts.status_code == 401

    unsafe_cross_origin = await client.put(
        f"/api/projects/{first['id']}/context",
        json={"context": {"note": "attempt"}},
        headers={"Origin": "https://attacker.example"},
    )
    assert unsafe_cross_origin.status_code == 401
    missing_origin = await client.put(
        f"/api/projects/{first['id']}/context",
        json={"context": {"note": "attempt"}},
    )
    assert missing_origin.status_code == 401

    safe_origin = await client.put(
        f"/api/projects/{first['id']}/context",
        json={"context": {"note": "allowed"}},
        headers={"Origin": ORIGIN},
    )
    assert safe_origin.status_code == 200

    logout = await client.delete("/api/auth/session", headers={"Origin": ORIGIN})
    assert logout.status_code == 204
    after_logout = await client.get(f"/api/projects/{first['id']}")
    assert after_logout.status_code == 401


async def test_session_rejects_missing_origin_on_login(client, production_auth):
    assert production_auth.production_auth_enabled
    project = await provision_project(client)
    response = await client.post(
        "/api/auth/session",
        json={"project_id": project["id"], "access_token": project["access_token"]},
    )
    assert response.status_code == 401


async def test_expired_session_returns_explicit_expired_state(client, db_factory, production_auth):
    assert production_auth.production_auth_enabled
    project = await provision_project(client)
    login = await client.post(
        "/api/auth/session",
        json={"project_id": project["id"], "access_token": project["access_token"]},
        headers={"Origin": ORIGIN},
    )
    assert login.status_code == 200
    session_cookie = client.cookies.get(security.PROJECT_SESSION_COOKIE)
    assert session_cookie is not None

    async with db_factory() as db:
        session_row = await ProjectSessionRepository(db).get_active(
            hash_access_key(session_cookie), datetime.now(timezone.utc) + timedelta(hours=1)
        )
        assert session_row is not None
        session_row.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
        await db.commit()

    expired = await client.get("/api/auth/session")
    assert expired.status_code == 401
    assert expired.json()["error_code"] == "SESSION_EXPIRED"
    protected = await client.get(f"/api/projects/{project['id']}")
    assert protected.status_code == 401


async def test_session_is_invalidated_when_project_token_is_rotated(client, production_auth):
    assert production_auth.production_auth_enabled
    project = await provision_project(client)
    login = await client.post(
        "/api/auth/session",
        json={"project_id": project["id"], "access_token": project["access_token"]},
        headers={"Origin": ORIGIN},
    )
    assert login.status_code == 200

    rotation = await client.post(
        f"/api/projects/{project['id']}/access-token", headers=admin_headers()
    )
    assert rotation.status_code == 200
    response = await client.get(f"/api/projects/{project['id']}")
    assert response.status_code == 401


async def test_project_creation_remains_admin_only(client, production_auth):
    assert production_auth.production_auth_enabled
    response = await client.post(
        "/api/projects",
        json={"name": "No token"},
        headers=project_headers("x" * 40),
    )
    assert response.status_code == 401
