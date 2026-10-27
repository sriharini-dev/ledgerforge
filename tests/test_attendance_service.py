"""
Unit Tests for Attendance and Monthly Summary Service.
Phase 2 - Task 6: Hand-count verification for 3 employees and specialized metrics.
"""

import pytest
from app.database import DatabaseSessionFactory
from app.services.attendance_service import (
    monthly_summary,
    EmployeeNotFoundError,
    InvalidMonthFormatError,
)


def test_monthly_summary_hand_count_employee_1():
    """
    Hand-Count Verification: EMP-0002 for April 2025 (2025-04).
    CSV Hand Count:
      - Total Logged Rows: 20
      - PRESENT: 2
      - WFH: 18
      - PAID_LEAVE: 0
      - ABSENT_LOP: 0
      - Late (late_flag == 'Y'): 1 (on 2025-04-09)
      - Overtime sum: 0.0
      - Missing Checkout: 0
    """
    with DatabaseSessionFactory() as db:
        summary = monthly_summary("EMP-0002", "2025-04", db)

        assert summary["employee_id"] == "EMP-0002"
        assert summary["total_logged_days"] == 20
        assert summary["days_present"] == 2
        assert summary["work_from_home"] == 18
        assert summary["paid_leave_days"] == 0
        assert summary["absent_days"] == 0
        assert summary["late_days"] == 1
        assert "2025-04-09" in summary["late_dates"]
        assert summary["overtime_hours"] == 0.0
        assert summary["missing_checkout_count"] == 0
        assert summary["loss_of_pay_days"] == 0.0


def test_monthly_summary_hand_count_employee_2():
    """
    Hand-Count Verification: EMP-0004 for April 2025 (2025-04).
    CSV Hand Count:
      - Total Logged Rows: 20
      - PRESENT: 12
      - WFH: 5
      - PAID_LEAVE: 3
      - ABSENT_LOP: 0
      - Late (late_flag == 'Y'): 0
      - Overtime sum: 0.0
      - Missing Checkout: 0
    """
    with DatabaseSessionFactory() as db:
        summary = monthly_summary("EMP-0004", "2025-04", db)

        assert summary["employee_id"] == "EMP-0004"
        assert summary["total_logged_days"] == 20
        assert summary["days_present"] == 12
        assert summary["work_from_home"] == 5
        assert summary["paid_leave_days"] == 3
        assert summary["absent_days"] == 0
        assert summary["late_days"] == 0
        assert summary["overtime_hours"] == 0.0
        assert summary["missing_checkout_count"] == 0
        assert summary["loss_of_pay_days"] == 0.0


def test_monthly_summary_hand_count_employee_3():
    """
    Hand-Count Verification: EMP-0006 for April 2025 (2025-04).
    CSV Hand Count:
      - Total Logged Rows: 20
      - PRESENT: 18
      - WFH: 1
      - PAID_LEAVE: 1
      - ABSENT_LOP: 0
      - Late (late_flag == 'Y'): 1
      - Overtime sum: 0.0
      - Missing Checkout: 0
    """
    with DatabaseSessionFactory() as db:
        summary = monthly_summary("EMP-0006", "2025-04", db)

        assert summary["employee_id"] == "EMP-0006"
        assert summary["total_logged_days"] == 20
        assert summary["days_present"] == 18
        assert summary["work_from_home"] == 1
        assert summary["paid_leave_days"] == 1
        assert summary["absent_days"] == 0
        assert summary["late_days"] == 1
        assert summary["overtime_hours"] == 0.0
        assert summary["missing_checkout_count"] == 0
        assert summary["loss_of_pay_days"] == 0.0


def test_monthly_summary_overtime_and_late():
    """
    Verification for EMP-0011 for April 2025 (has overtime hours logged).
    Hand Count:
      - Overtime sum: 1.50 hours
      - Late: 1
    """
    with DatabaseSessionFactory() as db:
        summary = monthly_summary("EMP-0011", "2025-04", db)

        assert summary["employee_id"] == "EMP-0011"
        assert summary["late_days"] == 1
        assert summary["overtime_hours"] == 1.5


def test_monthly_summary_missing_checkout_handling():
    """
    Verification for EMP-0004 for September 2025 (2025-09-30 has MISSING_CHECKOUT).
    """
    with DatabaseSessionFactory() as db:
        summary = monthly_summary("EMP-0004", "2025-09", db)

        assert summary["employee_id"] == "EMP-0004"
        assert summary["missing_checkout_count"] >= 1
        assert "2025-09-30" in summary["missing_checkout_dates"]
        assert "Credited as standard 8.0 hours worked" in summary["missing_checkout_policy"]


def test_invalid_employee_raises_error():
    with DatabaseSessionFactory() as db:
        with pytest.raises(EmployeeNotFoundError):
            monthly_summary("NON-EXISTENT-EMP", "2025-04", db)


def test_invalid_month_format_raises_error():
    with DatabaseSessionFactory() as db:
        with pytest.raises(InvalidMonthFormatError):
            monthly_summary("EMP-0002", "INVALID-MONTH", db)
