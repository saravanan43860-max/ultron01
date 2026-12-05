import uuid

import pytest

from app.api.deps import get_workspace_manager
from app.main import app
from app.services.workspace import WorkspaceManager


@pytest.fixture
def isolated_artifact_workspace(tmp_path):
    app.dependency_overrides[get_workspace_manager] = lambda: WorkspaceManager(
        tmp_path, max_files=20, max_file_size=1_000_000
    )
    yield tmp_path
    app.dependency_overrides.pop(get_workspace_manager, None)


async def test_artifact_api_registers_lists_gets_and_versions(client, isolated_artifact_workspace):
    project_id = (await client.post("/api/projects", json={"name": "Artifact API"})).json()["id"]
    other_id = (await client.post("/api/projects", json={"name": "Other Artifact API"})).json()["id"]
    created = await client.post(
        f"/api/projects/{project_id}/artifacts",
        json={
            "name": "Quarterly report",
            "artifact_type": "pdf",
            "location": "reports/q1.pdf",
            "metadata": {"format": "pdf"},
        },
    )
    assert created.status_code == 201
    artifact = created.json()
    assert artifact["artifact_type"] == "pdf"
    assert artifact["location"] == "versions/1/reports/q1.pdf"
    assert artifact["metadata"] == {"format": "pdf"}
    assert (await client.get(f"/api/projects/{project_id}/artifacts")).json() == [artifact]
    assert (await client.get(f"/api/projects/{project_id}/artifacts/{artifact['id']}")).json() == artifact

    created_version = await client.post(
        f"/api/projects/{project_id}/artifacts/{artifact['id']}/versions",
        json={"location": "reports/q1-final.pdf", "metadata": {"revision": 2}},
    )
    assert created_version.status_code == 201
    version2 = created_version.json()
    assert version2["version_number"] == 2
    assert version2["location"] == "versions/2/reports/q1-final.pdf"

    versions = await client.get(f"/api/projects/{project_id}/artifacts/{artifact['id']}/versions")
    assert [version["version_number"] for version in versions.json()] == [1, 2]
    latest = await client.get(f"/api/projects/{project_id}/artifacts/{artifact['id']}/versions/latest")
    assert latest.json()["id"] == version2["id"]
    exact = await client.get(
        f"/api/projects/{project_id}/artifacts/{artifact['id']}/versions/{version2['id']}"
    )
    assert exact.json() == version2

    assert (await client.get(f"/api/projects/{other_id}/artifacts/{artifact['id']}")).status_code == 404
    assert (
        await client.get(
            f"/api/projects/{other_id}/artifacts/{artifact['id']}/versions/{version2['id']}"
        )
    ).status_code == 404
    assert (await client.get(f"/api/projects/{other_id}/artifacts")).json() == []
    assert (await client.get(f"/api/projects/{uuid.uuid4()}/artifacts")).status_code == 404
    assert (await client.get(f"/api/projects/{project_id}/artifacts/{uuid.uuid4()}")).status_code == 404
    assert (
        await client.get(
            f"/api/projects/{project_id}/artifacts/{artifact['id']}/versions/{uuid.uuid4()}"
        )
    ).status_code == 404


async def test_artifact_api_rejects_bad_types_traversal_and_oversized_metadata(client, isolated_artifact_workspace):
    project_id = (await client.post("/api/projects", json={"name": "Validation API"})).json()["id"]
    base = f"/api/projects/{project_id}/artifacts"
    for payload in (
        {"name": "Bad", "artifact_type": "binary", "location": "file.bin"},
        {"name": "Traversal", "artifact_type": "pdf", "location": "../../outside.pdf"},
        {"name": "Oversized", "artifact_type": "pdf", "location": "file.pdf", "metadata": {"x": "z" * 20_000}},
    ):
        assert (await client.post(base, json=payload)).status_code == 422
