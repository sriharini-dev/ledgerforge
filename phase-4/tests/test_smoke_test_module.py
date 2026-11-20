from fastapi.testclient import TestClient
from app.main import app
from scripts.smoke_test import execute_smoke_tests

client = TestClient(app)

def test_health_check_passes_in_smoke_test():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["database"] == "connected"

def test_departments_check_passes_in_smoke_test():
    response = client.get("/api/v1/departments")
    assert response.status_code == 200
    assert "departments" in response.json()

def test_smoke_test_function_callable():
    assert callable(execute_smoke_tests)
