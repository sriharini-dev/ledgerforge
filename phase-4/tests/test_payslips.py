import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_owner_can_fetch_own_payslip():
    response = client.get(
        "/api/v1/payslips/EMP-0002/PR-2025-04?format=pdf",
        headers={"X-User-Id": "EMP-0002", "X-User-Role": "employee"}
    )
    assert response.status_code == 200
    assert response.content.startswith(b"%PDF")

def test_employee_cannot_fetch_another_employees_payslip():
    response = client.get(
        "/api/v1/payslips/EMP-0002/PR-2025-04",
        headers={"X-User-Id": "EMP-0003", "X-User-Role": "employee"}
    )
    assert response.status_code == 403

def test_hr_can_fetch_employee_payslip():
    response = client.get(
        "/api/v1/payslips/EMP-0002/PR-2025-04",
        headers={"X-User-Id": "HR-0001", "X-User-Role": "hr"}
    )
    assert response.status_code == 200

def test_stranger_cannot_fetch_payslip():
    response = client.get(
        "/api/v1/payslips/EMP-0002/PR-2025-04?format=pdf",
        headers={"X-User-Id": "EMP-0099", "X-User-Role": "employee"}
    )
    assert response.status_code == 403

def test_stranger_cannot_fetch_payslip_json():
    response = client.get(
        "/api/v1/payslips/EMP-0002/PR-2025-04?format=json",
        headers={"X-User-Id": "EMP-0099", "X-User-Role": "employee"}
    )
    assert response.status_code == 403
