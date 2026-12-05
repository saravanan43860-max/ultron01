import uuid

import pytest

from app.api import security
from app.core.config import Settings
from app.services.workspace import WorkspaceManager, WorkspaceSecurityError


@pytest.fixture
def production_auth(monkeypatch):
    settings = Settings(app_env="production", api_admin_key="admin-test-secret-do-not-leak")
    monkeypatch.setattr(security, "get_settings", lambda: settings)
    monkeypatch.setattr("app.api.routes.chat.get_settings", lambda: settings)
    return settings


async def test_project_access_token_scopes_protected_routes(client, production_auth):
    admin_headers = {"Authorization": "Bearer admin-test-secret-do-not-leak"}
    denied_create = await client.post("/api/projects", json={"name": "No access"})
    assert denied_create.status_code == 401
    first = await client.post(
        "/api/projects", json={"name": "Private A"}, headers=admin_headers
    )
    second = await client.post(
        "/api/projects", json={"name": "Private B"}, headers=admin_headers
    )
    assert first.status_code == second.status_code == 201
    first_body, second_body = first.json(), second.json()
    first_token, second_token = first_body["access_token"], second_body["access_token"]
    first_id = first_body["id"]

    assert first_token != second_token
    assert (await client.get(f"/api/projects/{first_id}")).status_code == 401
    authorized = await client.get(
        f"/api/projects/{first_id}", headers={"Authorization": f"Bearer {first_token}"}
    )
    assert authorized.status_code == 200
    assert first_token not in authorized.text
    cross_project = await client.get(
        f"/api/projects/{first_id}", headers={"Authorization": f"Bearer {second_token}"}
    )
    assert cross_project.status_code == 401
    assert first_id not in cross_project.text
    assert (await client.get("/api/projects")).status_code == 401
    assert (
        await client.get(
            "/api/projects",
            headers={"Authorization": f"Bearer {production_auth.api_admin_key}"},
        )
    ).status_code == 200


async def test_chat_and_conversation_routes_require_correct_project_token(client, production_auth):
    assert production_auth.production_auth_enabled
    admin_headers = {"Authorization": "Bearer admin-test-secret-do-not-leak"}
    created = (
        await client.post(
            "/api/projects", json={"name": "Chat project"}, headers=admin_headers
        )
    ).json()
    other = (
        await client.post(
            "/api/projects", json={"name": "Other chat project"}, headers=admin_headers
        )
    ).json()
    token = created["access_token"]
    chat = await client.post(
        "/api/chat",
        json={"project_id": created["id"], "message": "Hello"},
        headers={"Authorization": f"Bearer {token}"},
    )
    # The endpoint must reject missing provider configuration normally, after accepting authorization.
    assert chat.status_code == 503
    assert "admin-test-secret-do-not-leak" not in chat.text

    unauthenticated = await client.post(
        "/api/chat", json={"project_id": created["id"], "message": "Hello"}
    )
    assert unauthenticated.status_code == 401
    unauthenticated_stream = await client.post(
        "/api/chat/stream", json={"project_id": created["id"], "message": "Hello"}
    )
    assert unauthenticated_stream.status_code == 401
    conversation_id = uuid.uuid4()
    foreign = await client.get(
        f"/api/conversations/{conversation_id}/messages",
        headers={"Authorization": f"Bearer {other['access_token']}"},
    )
    assert foreign.status_code == 404


def test_workspace_rejects_unsafe_windows_filenames_and_symlinks(tmp_path):
    manager = WorkspaceManager(tmp_path, max_files=20, max_file_size=100_000)
    workspace = manager.create(uuid.uuid4())
    for filename in ("folder//double.pdf", "folder/../escape.pdf", "C:\\outside.pdf", "folder:stream", "NUL.txt"):
        with pytest.raises(WorkspaceSecurityError):
            workspace.resolve(filename)

    target = workspace.path / "real"
    target.mkdir()
    (target / "safe.txt").write_text("safe", encoding="utf-8")
    link = workspace.path / "alias"
    try:
        link.symlink_to(target, target_is_directory=True)
    except OSError as exc:
        pytest.skip(f"Symlink creation is unavailable in this environment: {exc}")

    with pytest.raises(WorkspaceSecurityError, match="Symbolic links"):
        workspace.resolve("alias/safe.txt")
    with pytest.raises(WorkspaceSecurityError, match="Symbolic links"):
        workspace.list_files()


def test_production_mode_requires_admin_secret_configuration():
    from app.core.config import validate_production_settings

    invalid_settings = Settings(app_env="production", api_admin_key="")
    with pytest.raises(RuntimeError, match="API_ADMIN_KEY"):
        validate_production_settings(invalid_settings)
