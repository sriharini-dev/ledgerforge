"""
Unit Tests for Leave Service Engine.
Phase 2 - Task 6: Working day counting, leave applications, approvals, and balance management.
"""

from datetime import date
from decimal import Decimal
import pytest
from sqlalchemy import delete

from app.database import DatabaseSessionFactory
from app.models.holiday import Holiday
from app.models.leave import LeaveBalance, LeaveRequest
from app.services.leave_service import (
    calculate_working_days,
    apply_leave,
    approve_leave,
    reject_leave,
    get_leave_balance,
    InsufficientLeaveBalanceError,
    ZeroWorkingDaysError,
    InvalidDateRangeError,
)


@pytest.fixture(autouse=True)
def cleanup_test_leave_artifacts():
    """Ensure tests do not pollute database state across test runs."""
    # Capture initial balances for EMP-0002 and EMP-0004
    with DatabaseSessionFactory() as db:
        b2 = get_leave_balance("EMP-0002", "FY2026-27", db)
        b2_snapshot = (b2.cl_balance, b2.cl_used, b2.pending_days) if b2 else None
        b4 = get_leave_balance("EMP-0004", "FY2026-27", db)
        b4_snapshot = (b4.sl_balance, b4.sl_used, b4.pending_days) if b4 else None

    yield

    # Clean up any created test leave requests and restore balances
    with DatabaseSessionFactory() as db:
        db.execute(delete(LeaveRequest).where(LeaveRequest.leave_request_id > "LR-003441"))
        if b2_snapshot:
            b2_cur = get_leave_balance("EMP-0002", "FY2026-27", db)
            if b2_cur:
                b2_cur.cl_balance, b2_cur.cl_used, b2_cur.pending_days = b2_snapshot
        if b4_snapshot:
            b4_cur = get_leave_balance("EMP-0004", "FY2026-27", db)
            if b4_cur:
                b4_cur.sl_balance, b4_cur.sl_used, b4_cur.pending_days = b4_snapshot
        db.commit()


def test_calculate_working_days_skips_weekends():
    """Verify that a Saturday-Sunday span has 0 working days, and Mon-Fri has 5."""
    with DatabaseSessionFactory() as db:
        # 2026-05-02 is Saturday, 2026-05-03 is Sunday
        days_weekend, skipped_we, _ = calculate_working_days(
            date(2026, 5, 2), date(2026, 5, 3), db
        )
        assert days_weekend == Decimal("0")
        assert len(skipped_we) == 2

        # 2026-05-04 (Mon) to 2026-05-08 (Fri)
        days_weekdays, _, _ = calculate_working_days(
            date(2026, 5, 4), date(2026, 5, 8), db
        )
        assert days_weekdays == Decimal("5")


def test_calculate_working_days_skips_declared_holidays():
    """Verify that dates declared in the holidays table are skipped."""
    with DatabaseSessionFactory() as db:
        holiday = db.get(Holiday, date(2025, 4, 14))
        if holiday:
            days, _, skipped_holidays = calculate_working_days(
                date(2025, 4, 14), date(2025, 4, 15), db
            )
            assert days == Decimal("1")
            assert date(2025, 4, 14) in skipped_holidays


def test_invalid_date_range_raises_error():
    with DatabaseSessionFactory() as db:
        with pytest.raises(InvalidDateRangeError):
            calculate_working_days(date(2026, 5, 10), date(2026, 5, 1), db)


def test_zero_working_days_application_raises_error():
    with DatabaseSessionFactory() as db:
        with pytest.raises(ZeroWorkingDaysError):
            apply_leave(
                employee_id="EMP-0002",
                leave_type_code="CL",
                start_date=date(2026, 5, 2),
                end_date=date(2026, 5, 3),
                reason="Weekend trip",
                database_session=db,
            )


def test_leave_application_and_approval_lifecycle():
    """Full cycle: Apply -> Pending -> Approve -> Balance Deducted."""
    with DatabaseSessionFactory() as db:
        employee_id = "EMP-0002"
        fy = "FY2026-27"
        initial_balance = get_leave_balance(employee_id, fy, db)
        assert initial_balance is not None

        orig_cl_balance = initial_balance.cl_balance
        orig_cl_used = initial_balance.cl_used
        orig_pending = initial_balance.pending_days

        # Apply for 2 working days (Tue 2026-05-05 to Wed 2026-05-06)
        req = apply_leave(
            employee_id=employee_id,
            leave_type_code="CL",
            start_date=date(2026, 5, 5),
            end_date=date(2026, 5, 6),
            reason="Personal work",
            database_session=db,
        )

        assert req.status == "Pending"
        assert req.days == Decimal("2")

        balance_after_apply = get_leave_balance(employee_id, fy, db)
        assert balance_after_apply.pending_days == orig_pending + Decimal("2")
        assert balance_after_apply.cl_balance == orig_cl_balance

        # Approve the request
        approved_req = approve_leave(
            leave_request_id=req.leave_request_id,
            approver_id="EMP-0001",
            database_session=db,
        )

        assert approved_req.status == "Approved"
        assert approved_req.approver_id == "EMP-0001"

        balance_after_approve = get_leave_balance(employee_id, fy, db)
        assert balance_after_approve.cl_balance == orig_cl_balance - Decimal("2")
        assert balance_after_approve.cl_used == orig_cl_used + Decimal("2")
        assert balance_after_approve.pending_days == orig_pending


def test_leave_application_and_rejection_lifecycle():
    """Cycle: Apply -> Pending -> Reject -> Pending released, balance unchanged."""
    with DatabaseSessionFactory() as db:
        employee_id = "EMP-0004"
        fy = "FY2026-27"
        initial_balance = get_leave_balance(employee_id, fy, db)
        assert initial_balance is not None

        orig_sl_balance = initial_balance.sl_balance
        orig_sl_used = initial_balance.sl_used
        orig_pending = initial_balance.pending_days

        # Apply for 1 day SL
        req = apply_leave(
            employee_id=employee_id,
            leave_type_code="SL",
            start_date=date(2026, 5, 7),
            end_date=date(2026, 5, 7),
            reason="Fever",
            database_session=db,
        )

        assert req.status == "Pending"
        assert req.days == Decimal("1")

        # Reject the request
        rejected_req = reject_leave(
            leave_request_id=req.leave_request_id,
            approver_id="EMP-0001",
            rejection_reason="Project delivery deadline",
            database_session=db,
        )

        assert rejected_req.status == "Rejected"
        assert "Project delivery deadline" in rejected_req.reason

        balance_after_reject = get_leave_balance(employee_id, fy, db)
        assert balance_after_reject.sl_balance == orig_sl_balance
        assert balance_after_reject.sl_used == orig_sl_used
        assert balance_after_reject.pending_days == orig_pending


def test_insufficient_leave_balance_handling():
    """Verify that requesting more days than balance raises error or auto-rejects."""
    with DatabaseSessionFactory() as db:
        employee_id = "EMP-0004"
        fy = "FY2026-27"
        balance = get_leave_balance(employee_id, fy, db)
        assert balance is not None

        # Request 100 working days (which exceeds balance)
        with pytest.raises(InsufficientLeaveBalanceError):
            apply_leave(
                employee_id=employee_id,
                leave_type_code="CL",
                start_date=date(2026, 6, 1),
                end_date=date(2026, 10, 30),
                reason="Long sabbatical",
                database_session=db,
                auto_reject_if_insufficient=False,
            )

        # With auto_reject_if_insufficient=True, creates request directly as Rejected
        req = apply_leave(
            employee_id=employee_id,
            leave_type_code="CL",
            start_date=date(2026, 6, 1),
            end_date=date(2026, 10, 30),
            reason="Long sabbatical",
            database_session=db,
            auto_reject_if_insufficient=True,
        )
        assert req.status == "Rejected"
        assert "Auto-Rejected: Insufficient CL balance" in req.reason
