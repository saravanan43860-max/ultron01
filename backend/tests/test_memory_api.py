import uuid

from app.repositories.chat_repo import ConversationRepository
from app.repositories.project_repo import ProjectRepository


async def _create_project(client, name):
    response = await client.post("/api/projects", json={"name": name})
    assert response.status_code == 201
    return response.json()["id"]


async def test_memory_api_crud(client):
    project_id = await _create_project(client, "Memory API")
    created = await client.post(
        f"/api/projects/{project_id}/memories",
        json={
            "memory_type": "user_preference",
            "content": "Prefer short answers.",
            "metadata": {"source": "user"},
            "importance": 4,
        },
    )
    assert created.status_code == 201
    memory = created.json()
    assert memory["project_id"] == project_id
    assert memory["memory_type"] == "user_preference"
    assert memory["metadata"] == {"source": "user"}
    assert (await client.get(f"/api/projects/{project_id}/memories")).json()[0]["id"] == memory["id"]
    assert (await client.get(f"/api/projects/{project_id}/memories/{memory['id']}")).status_code == 200

    patched = await client.patch(
        f"/api/projects/{project_id}/memories/{memory['id']}",
        json={"memory_type": "decision", "content": "Use concise responses.", "importance": 5},
    )
    assert patched.status_code == 200
    assert patched.json()["memory_type"] == "decision"
    assert patched.json()["content"] == "Use concise responses."
    assert (await client.delete(f"/api/projects/{project_id}/memories/{memory['id']}")).status_code == 204
    assert (await client.get(f"/api/projects/{project_id}/memories/{memory['id']}")).status_code == 404


async def test_memory_api_enforces_project_and_conversation_isolation(client, db_factory):
    project_a = await _create_project(client, "A")
    project_b = await _create_project(client, "B")
    async with db_factory() as session:
        conversation_a = await ConversationRepository(session).create(uuid.UUID(project_a), "A conversation")
        conversation_b = await ConversationRepository(session).create(uuid.UUID(project_b), "B conversation")

    created = await client.post(
        f"/api/projects/{project_a}/memories",
        json={"memory_type": "fact", "content": "A-only", "conversation_id": str(conversation_a.id)},
    )
    assert created.status_code == 201
    memory_id = created.json()["id"]
    assert (await client.get(f"/api/projects/{project_b}/memories/{memory_id}")).status_code == 404
    assert (await client.get(
        f"/api/projects/{project_a}/memories", params={"conversation_id": str(conversation_b.id)}
    )).status_code == 404
    assert (await client.post(
        f"/api/projects/{project_a}/memories",
        json={"memory_type": "fact", "content": "foreign conversation", "conversation_id": str(conversation_b.id)},
    )).status_code == 404


async def test_memory_api_invalid_ids_and_inputs(client):
    assert (await client.get(f"/api/projects/{uuid.uuid4()}/memories")).status_code == 404
    assert (await client.get("/api/projects/not-a-uuid/memories")).status_code == 422

    project_id = await _create_project(client, "Validation")
    assert (await client.get(f"/api/projects/{project_id}/memories/not-a-uuid")).status_code == 422
    invalid_type = await client.post(
        f"/api/projects/{project_id}/memories", json={"memory_type": "uncontrolled", "content": "x"}
    )
    assert invalid_type.status_code == 422
    oversized = await client.post(
        f"/api/projects/{project_id}/memories",
        json={"memory_type": "fact", "content": "x", "metadata": {"large": "x" * 20_000}},
    )
    assert oversized.status_code == 422
    assert (await client.patch(f"/api/projects/{project_id}/memories/{uuid.uuid4()}", json={})).status_code == 422


async def test_project_context_api_round_trip_and_limits(client):
    project_id = await _create_project(client, "Context")
    put = await client.put(
        f"/api/projects/{project_id}/context",
        json={"context": {"audience": "teachers", "requirements": ["offline-first"]}},
    )
    assert put.status_code == 200
    assert put.json()["context"]["audience"] == "teachers"
    assert (await client.get(f"/api/projects/{project_id}/context")).json() == put.json()

    invalid = await client.put(
        f"/api/projects/{project_id}/context", json={"context": {"large": "x" * 70_000}}
    )
    assert invalid.status_code == 422
    assert (await client.get(f"/api/projects/{uuid.uuid4()}/context")).status_code == 404
