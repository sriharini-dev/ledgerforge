import pytest
from unittest.mock import patch
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health_check_healthy():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] in ("ok", "healthy")
    assert data["database"] == "connected"
    assert "timestamp" in data
    assert "version" in data

def test_health_check_database_failure():
    with patch("app.main.DatabaseSessionFactory") as mock_db:
        mock_db.side_effect = Exception("Database connection refused")
        response = client.get("/health")
        assert response.status_code == 503
        data = response.json()
        assert data["status"] == "unhealthy"
        assert data["database"] == "disconnected"
        assert "Database connection refused" in data["error"]

def test_json_logging_middleware_headers():
    response = client.get("/health")
    assert response.status_code == 200
    assert "X-Request-ID" in response.headers
