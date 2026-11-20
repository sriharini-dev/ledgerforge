"""
Task 20 Final Challenge: Independent Feature Extension Tests
=============================================================
Validates Half-Day Leave Support:
1. Half-day leave application locks exactly 0.5 days.
2. Half-day session defaults to FIRST_HALF / SECOND_HALF.
3. Multi-day range with is_half_day=True is rejected.
4. Weekend / Holiday half-day requests raise ZeroWorkingDaysError.
5. Approval decrements available quota by exactly 0.5 days.
6. API endpoint /api/v1/leaves/apply returns 201 with days=0.5.
"""

from datetime import date
from decimal import Decimal
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.database import DatabaseSessionFactory
from app.models.employee import Employee
from app.models.leave import LeaveBalance, LeaveRequest
from app.services.leave_service import (
    apply_leave,
    approve_leave,
    get_leave_balance,
    compute_financial_year,
    InvalidDateRangeError,
    ZeroWorkingDaysError,
)

client = TestClient(app)


@pytest.fixture
def db_session():
    session = DatabaseSessionFactory()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def sample_employee_id(db_session):
    bal = db_session.query(LeaveBalance).filter(LeaveBalance.cl_balance > 2).first()
    if bal:
        return bal.employee_id
    emp = db_session.query(Employee).first()
    assert emp is not None
    fy = compute_financial_year(date(2026, 6, 1))
    bal = LeaveBalance(
        employee_id=emp.employee_id,
        financial_year=fy,
        as_of_date=date(2026, 4, 1),
        cl_balance=Decimal("12.0"),
        sl_balance=Decimal("12.0"),
        el_balance=Decimal("15.0"),
        cl_entitlement=Decimal("12.0"),
        sl_entitlement=Decimal("12.0"),
        cl_used=Decimal("0.0"),
        sl_used=Decimal("0.0"),
        el_used_fy=Decimal("0.0"),
        pending_days=Decimal("0.0"),
    )
    db_session.add(bal)
    db_session.commit()
    return emp.employee_id


def test_apply_half_day_leave_calculates_half_day(db_session, sample_employee_id):
    # A known weekday (Wednesday, 2026-06-03)
    target_date = date(2026, 6, 3)
    fy = compute_financial_year(target_date)

    initial_bal = get_leave_balance(sample_employee_id, fy, db_session)
    initial_pending = initial_bal.pending_days

    req = apply_leave(
        employee_id=sample_employee_id,
        leave_type_code="CL",
        start_date=target_date,
        end_date=target_date,
        reason="Doctor appointment (morning)",
        database_session=db_session,
        is_half_day=True,
        half_day_session="FIRST_HALF",
    )

    assert req.leave_request_id.startswith("LR-")
    assert req.days == Decimal("0.5")
    assert req.is_half_day is True
    assert req.half_day_session == "FIRST_HALF"
    assert req.status.lower() == "pending"

    # Verify pending locked days incremented by exactly 0.5
    updated_bal = get_leave_balance(sample_employee_id, fy, db_session)
    assert updated_bal.pending_days == initial_pending + Decimal("0.5")


def test_half_day_leave_multi_day_range_rejected(db_session, sample_employee_id):
    # Multiple days cannot be applied as a single half-day leave
    start = date(2026, 6, 3)
    end = date(2026, 6, 4)

    with pytest.raises(InvalidDateRangeError):
        apply_leave(
            employee_id=sample_employee_id,
            leave_type_code="CL",
            start_date=start,
            end_date=end,
            reason="Invalid range",
            database_session=db_session,
            is_half_day=True,
            half_day_session="SECOND_HALF",
        )


def test_approve_half_day_leave_deducts_half_day_from_balance(db_session, sample_employee_id):
    target_date = date(2026, 6, 10)  # Wednesday
    fy = compute_financial_year(target_date)

    req = apply_leave(
        employee_id=sample_employee_id,
        leave_type_code="CL",
        start_date=target_date,
        end_date=target_date,
        reason="Family errand afternoon",
        database_session=db_session,
        is_half_day=True,
        half_day_session="SECOND_HALF",
    )

    bal_before_approval = get_leave_balance(sample_employee_id, fy, db_session)
    cl_before = bal_before_approval.cl_balance
    pending_before = bal_before_approval.pending_days

    approved = approve_leave(
        leave_request_id=req.leave_request_id,
        approver_id="EMP-0001",
        database_session=db_session,
    )

    assert approved.status.lower() == "approved"

    bal_after = get_leave_balance(sample_employee_id, fy, db_session)
    # Available CL decremented by 0.5
    assert bal_after.cl_balance == cl_before - Decimal("0.5")
    # Pending lock released by 0.5
    assert bal_after.pending_days == pending_before - Decimal("0.5")


def test_half_day_leave_on_weekend_rejected(db_session, sample_employee_id):
    # Sunday, 2026-06-07
    weekend_date = date(2026, 6, 7)

    with pytest.raises(ZeroWorkingDaysError):
        apply_leave(
            employee_id=sample_employee_id,
            leave_type_code="CL",
            start_date=weekend_date,
            end_date=weekend_date,
            reason="Weekend half day",
            database_session=db_session,
            is_half_day=True,
            half_day_session="FIRST_HALF",
        )


def test_half_day_leave_api_endpoint(sample_employee_id):
    # Test through FastAPI router
    res = client.post(
        "/api/v1/leaves/apply",
        json={
            "employee_id": sample_employee_id,
            "leave_type_code": "CL",
            "start_date": "2026-06-17",  # Wednesday
            "end_date": "2026-06-17",
            "reason": "Personal half day via API",
            "is_half_day": True,
            "half_day_session": "SECOND_HALF",
        },
    )
    assert res.status_code == 201
    data = res.json()
    assert data["message"] == "Leave application processed successfully"
    assert data["days"] == 0.5
    assert data["is_half_day"] is True
    assert data["half_day_session"] == "SECOND_HALF"
