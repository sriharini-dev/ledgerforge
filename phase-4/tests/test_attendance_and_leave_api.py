"""
Integration Tests for Attendance and Leave REST API Endpoints.
Phase 2 - Task 6: Testing FastAPI endpoints.
"""

from datetime import date
from decimal import Decimal
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete

from app.main import app
from app.database import DatabaseSessionFactory
from app.models.leave import LeaveRequest, LeaveBalance
from app.services.leave_service import get_leave_balance

client = TestClient(app)


@pytest.fixture(autouse=True)
def cleanup_api_leave_artifacts():
    """Ensure test leave requests are cleaned up."""
    yield
    with DatabaseSessionFactory() as db:
        db.execute(delete(LeaveRequest).where(LeaveRequest.leave_request_id > "LR-003441"))
        # Reset EMP-0002 balance
        b2 = get_leave_balance("EMP-0002", "FY2026-27", db)
        if b2:
            b2.pending_days = Decimal("0.0")
            b2.cl_balance = Decimal("12.0")
            b2.cl_used = Decimal("0.0")
        db.commit()


def test_api_get_monthly_attendance_summary():
    """GET /employees/EMP-0002/attendance/summary?month=2025-04"""
    response = client.get("/api/v1/employees/EMP-0002/attendance/summary?month=2025-04")
    assert response.status_code == 200
    data = response.json()

    assert data["employee_id"] == "EMP-0002"
    assert data["days_present"] == 2
    assert data["work_from_home"] == 18
    assert data["late_days"] == 1
    assert data["overtime_hours"] == 0.0


def test_api_get_leave_balance():
    """GET /employees/EMP-0002/leave-balance?financial_year=FY2026-27"""
    response = client.get("/api/v1/employees/EMP-0002/leave-balance?financial_year=FY2026-27")
    assert response.status_code == 200
    data = response.json()

    assert data["employee_id"] == "EMP-0002"
    assert data["financial_year"] == "FY2026-27"
    assert "cl_balance" in data
    assert "sl_balance" in data
    assert "el_balance" in data


def test_api_apply_and_approve_leave():
    """POST /leaves/apply -> POST /leaves/{id}/approve"""
    # 1. Apply
    apply_payload = {
        "employee_id": "EMP-0002",
        "leave_type_code": "CL",
        "start_date": "2026-05-05",
        "end_date": "2026-05-06",
        "reason": "Family function",
    }
    apply_resp = client.post("/api/v1/leaves/apply", json=apply_payload)
    assert apply_resp.status_code == 201
    apply_data = apply_resp.json()
    req_id = apply_data["leave_request_id"]
    assert apply_data["status"] == "Pending"
    assert apply_data["days"] == 2.0

    # 2. Approve
    approve_payload = {"approver_id": "EMP-0001"}
    approve_resp = client.post(f"/api/v1/leaves/{req_id}/approve", json=approve_payload)
    assert approve_resp.status_code == 200
    approve_data = approve_resp.json()
    assert approve_data["status"] == "Approved"
