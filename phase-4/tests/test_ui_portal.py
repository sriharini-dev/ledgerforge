from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_root_serves_html_portal():
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers.get("content-type", "")
    assert "LedgerForge Cloud Portal" in response.text
    assert "Sign In to LedgerForge" in response.text

def test_ui_alias_serves_html_portal():
    response = client.get("/ui")
    assert response.status_code == 200
    assert "text/html" in response.headers.get("content-type", "")
    assert "Execute Payroll Story" in response.text
