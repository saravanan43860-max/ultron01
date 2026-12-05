import uuid


async def test_project_crud(client):
    r = await client.post("/api/projects", json={"name": "Zenkart Clothing Website", "project_type": "website"})
    assert r.status_code == 201
    pid = r.json()["id"]

    assert (await client.get("/api/projects")).json()[0]["name"] == "Zenkart Clothing Website"
    assert (await client.get(f"/api/projects/{pid}")).status_code == 200
    assert (await client.delete(f"/api/projects/{pid}")).status_code == 204
    assert (await client.get(f"/api/projects/{pid}")).status_code == 404


async def test_structured_errors(client):
    r = await client.get(f"/api/projects/{uuid.uuid4()}")
    assert r.json() == {"success": False, "error_code": "NOT_FOUND", "message": "Project not found.", "retryable": False}
    bad = await client.post("/api/projects", json={"name": ""})
    assert bad.status_code == 422 and bad.json()["error_code"] == "VALIDATION_ERROR"


async def test_health_hides_secrets(client):
    body = (await client.get("/api/health")).json()
    assert "llm_configured" in body and "llm_api_key" not in body
