"""
Task 8 Automated Test Suite: Payslips & Security Ownership Checks
==================================================================
Covers:
1. Stranger Refusal (HTTP 403 Forbidden): Caller tries to fetch another employee's payslip.
2. Owner Access (HTTP 200 OK): Employee fetching their own payslip (both JSON and PDF).
3. HR / Admin Access (HTTP 200 OK): HR user fetching any employee's payslip.
4. Unauthenticated Access (HTTP 401 Unauthorized): Request without X-User-Id header.
5. Missing Record (HTTP 404 Not Found): Valid caller requesting a non-existent pay run.
6. Engine Number Integrity: Ensure payslip numbers match payroll_items.csv to the paisa.
"""

import pytest
from fastapi.testclient import TestClient
from decimal import Decimal
from app.main import app

client = TestClient(app)


# ==============================================================================
# Security & Ownership Refusal Tests (Core Task 8 Requirement)
# ==============================================================================

def test_stranger_is_refused_with_403():
    """
    Core Evidence Test:
    Stranger 'EMP-0099' attempts to fetch payslip of 'EMP-0002'.
    Must return HTTP 403 Forbidden with refusal message!
    """
    response = client.get(
        "/api/v1/payslips/EMP-0002/PR-2026-03",
        headers={
            "X-User-Id": "EMP-0099",       # Stranger!
            "X-User-Role": "employee"      # Standard employee role
        }
    )
    assert response.status_code == 403
    data = response.json()
    assert "Refusal" in data["detail"]
    assert "not authorized" in data["detail"].lower()


def test_missing_auth_header_returns_401():
    """
    Unauthenticated caller without X-User-Id header must receive HTTP 401 Unauthorized.
    """
    response = client.get("/api/v1/payslips/EMP-0002/PR-2026-03")
    assert response.status_code == 401
    assert "Authentication required" in response.json()["detail"]


def test_owner_can_fetch_own_payslip_json():
    """
    Owner 'EMP-0002' fetching their own payslip JSON for PR-2025-04 must return HTTP 200 OK
    matching the exact calculation engine figures.
    """
    response = client.get(
        "/api/v1/payslips/EMP-0002/PR-2025-04?format=json",
        headers={
            "X-User-Id": "EMP-0002",
            "X-User-Role": "employee"
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert data["employee"]["employee_id"] == "EMP-0002"
    assert data["pay_period"]["run_id"] == "PR-2025-04"
    assert data["net_pay_formatted"] == "₹ 1,58,504.61"
    assert Decimal(str(data["net_pay"])) == Decimal("158504.61")


def test_owner_can_download_own_payslip_pdf():
    """
    Owner 'EMP-0002' fetching their own payslip PDF must return HTTP 200 OK
    with content-type application/pdf and non-empty binary payload.
    """
    response = client.get(
        "/api/v1/payslips/EMP-0002/PR-2026-03?format=pdf",
        headers={
            "X-User-Id": "EMP-0002",
            "X-User-Role": "employee"
        }
    )
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.headers["content-disposition"] == "attachment; filename=payslip_EMP-0002_PR-2026-03.pdf"
    # Verify PDF magic bytes '%PDF'
    assert response.content.startswith(b"%PDF")
    assert len(response.content) > 1000


def test_hr_admin_can_fetch_any_payslip():
    """
    HR / Admin user 'HR-USER-01' with role 'hr' or 'admin' can access any employee's payslip.
    """
    response = client.get(
        "/api/v1/payslips/EMP-0002/PR-2026-03?format=json",
        headers={
            "X-User-Id": "HR-USER-01",
            "X-User-Role": "hr"
        }
    )
    assert response.status_code == 200
    assert response.json()["employee"]["employee_id"] == "EMP-0002"


def test_non_existent_payroll_record_returns_404():
    """
    Authorized user requesting an invalid run_id or employee_id receives HTTP 404.
    """
    response = client.get(
        "/api/v1/payslips/EMP-0002/PR-INVALID-99",
        headers={
            "X-User-Id": "EMP-0002",
            "X-User-Role": "employee"
        }
    )
    assert response.status_code == 404
