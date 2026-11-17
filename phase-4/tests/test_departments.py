from fastapi.testclient import TestClient
from app.main import app
from app.data import DEPARTMENTS

client = TestClient(app)


def test_departments_returns_list():
    response = client.get("/api/v1/departments")
    assert response.status_code == 200
    data = response.json()
    assert "departments" in data
    assert isinstance(data["departments"], list)


def test_departments_count_is_11():
    response = client.get("/api/v1/departments")
    assert response.status_code == 200
    data = response.json()
    assert data["count"] == len(DEPARTMENTS)
    assert len(data["departments"]) == len(DEPARTMENTS)


def test_departments_data_matches():
    response = client.get("/api/v1/departments")
    data = response.json()
    assert data["departments"] == DEPARTMENTS