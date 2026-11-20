"""
Test: Health Endpoint

/health call pannaa {"status": "ok"} varanumaa nu check pannrom.
Idhu server alive-aa nu confirm pannum.

Run: pytest tests/test_health.py
"""

from fastapi.testclient import TestClient
from app.main import app

# TestClient — browser illama code-layey API call panna use pannrom
client = TestClient(app)


def test_health_returns_ok():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] in ("ok", "healthy")
