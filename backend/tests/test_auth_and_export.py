from fastapi.testclient import TestClient
from backend.app import main


def test_protected_route_rejects_missing_token():
    client = TestClient(main.app)
    response = client.post("/api/parse-query", json={"query": "analyst"})
    assert response.status_code == 401


def test_health_is_public_and_singapore_locked():
    response = TestClient(main.app).get("/health")
    assert response.json()["country"] == "Singapore"
