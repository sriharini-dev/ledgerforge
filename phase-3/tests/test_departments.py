"""
Test: Departments Endpoint

/departments call pannaa:
  - 200 status varanumaa
  - 11 departments varanumaa
  - "departments" key irukkanumaa
  nu check pannrom.

Run: pytest tests/test_departments.py
"""

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_departments_returns_list():
    """GET /departments should return a list of departments"""
    response = client.get("/departments")

    assert response.status_code == 200

    data = response.json()

    # "departments" key irukkanumaa check
    assert "departments" in data

    # List-aa nu check
    assert isinstance(data["departments"], list)


def test_departments_count_is_11():
    """GET /departments should return exactly 11 departments"""
    response = client.get("/departments")
    data = response.json()

    # Exactly 11 departments varanumaa check
    assert data["count"] == 11
    assert len(data["departments"]) == 11
