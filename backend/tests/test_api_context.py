from app.main import app
from fastapi.testclient import TestClient

client = TestClient(app)
HEADERS = {"X-Analyst-ID": "analyst-local", "X-Project-ID": "project-local"}


def test_health():
    response = client.get("/health")
    assert response.status_code == 200 and response.json() == {"status": "ok"}


def test_local_context_is_resolved():
    response = client.get("/api/v1/projects/project-local/context", headers=HEADERS)
    assert response.status_code == 200
    assert response.json() == {"analyst_id": "analyst-local", "project_id": "project-local"}


def test_missing_context_is_denied():
    response = client.get("/api/v1/projects/project-local/context")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "CONTEXT_REQUIRED"


def test_unknown_actor_is_denied():
    headers = {**HEADERS, "X-Analyst-ID": "attacker"}
    response = client.get("/api/v1/projects/project-local/context", headers=headers)
    assert response.status_code == 403


def test_cross_project_resource_is_denied():
    response = client.get("/api/v1/projects/other/context", headers=HEADERS)
    assert response.status_code == 403


def test_project_context_openapi_response_is_typed():
    schema = app.openapi()
    response_schema = schema["paths"]["/api/v1/projects/{project_id}/context"]["get"][
        "responses"
    ]["200"]["content"]["application/json"]["schema"]
    assert response_schema["$ref"] == "#/components/schemas/ProjectContextResponse"
    properties = schema["components"]["schemas"]["ProjectContextResponse"]["properties"]
    assert properties["analyst_id"]["type"] == "string"
    assert properties["project_id"]["type"] == "string"
