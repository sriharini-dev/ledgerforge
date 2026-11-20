from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_check_remains_at_root():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] in ("ok", "healthy")


def test_departments_available_under_api_v1():
    response = client.get("/api/v1/departments")
    assert response.status_code == 200
    data = response.json()
    assert "departments" in data
    assert "count" in data
    assert data["count"] > 0


def test_unversioned_departments_returns_404():
    response = client.get("/departments")
    assert response.status_code == 404


def test_api_v1_openapi_docs_registered():
    response = client.get("/openapi.json")
    assert response.status_code == 200
    schema = response.json()
    assert schema["info"]["version"] == "1.0.0-rc1"
    paths = schema.get("paths", {})
    assert "/health" in paths
    assert "/api/v1/departments" in paths
    assert "/departments" not in paths