"""
Attendance and Monthly Summary Service Module for LedgerForge.
Phase 2 - Task 6: Time & Attendance Aggregation and Monthly Payroll Metrics.

Provides enterprise-grade, readable, and verbose functions for:
1. Monthly Attendance Summary: Computes verified counts of present days, WFH days,
   absent/loss-of-pay days, unpaid half days, paid leaves, late arrivals, overtime hours,
   and data quality flags (MISSING_CHECKOUT).
2. Date parsing and month boundary calculations (calendar boundaries).
"""

import calendar
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple, Union
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.employee import Employee
from app.models.attendance import Attendance


# ==============================================================================
# DOMAIN EXCEPTIONS
# ==============================================================================
class AttendanceServiceError(Exception):
    """Base exception for attendance service errors."""
    pass


class EmployeeNotFoundError(AttendanceServiceError):
    """Raised when the requested employee does not exist in the database."""
    pass


class InvalidMonthFormatError(AttendanceServiceError):
    """Raised when the provided month string cannot be parsed into year and month."""
    pass


# ==============================================================================
# HELPER: MONTH BOUNDARY PARSER
# ==============================================================================
def parse_month_boundaries(month_input: Union[str, date, datetime]) -> Tuple[date, date, str]:
    """
    Parses a month input into the first and last calendar dates of that month.

    Supported Formats:
        - String: 'YYYY-MM' (e.g. '2025-04') or 'YYYY-M' (e.g. '2025-4')
        - Date / Datetime object: extracts year and month

    Returns:
        Tuple of (month_start_date, month_end_date, formatted_month_str)

    Raises:
        InvalidMonthFormatError: If the month format is invalid.
    """
    if isinstance(month_input, (date, datetime)):
        year = month_input.year
        month = month_input.month
    elif isinstance(month_input, str):
        cleaned = month_input.strip()
        try:
            parts = cleaned.split("-")
            if len(parts) != 2:
                raise ValueError
            year = int(parts[0])
            month = int(parts[1])
            if not (1 <= month <= 12):
                raise ValueError
        except Exception:
            raise InvalidMonthFormatError(
                f"Invalid month string '{month_input}'. Expected 'YYYY-MM' format (e.g. '2025-04')."
            )
    else:
        raise InvalidMonthFormatError(
            f"Unsupported type '{type(month_input)}' for month. Expected string or date object."
        )

    month_start_date = date(year, month, 1)
    _, last_day = calendar.monthrange(year, month)
    month_end_date = date(year, month, last_day)
    formatted_month_str = f"{year:04d}-{month:02d}"

    return month_start_date, month_end_date, formatted_month_str


# ==============================================================================
# CORE FUNCTION: monthly_summary(employee, month)
# ==============================================================================
def monthly_summary(
    employee_id: str,
    month: Union[str, date, datetime],
    database_session: Session,
) -> Dict[str, Any]:
    """
    Computes trusted monthly attendance numbers for an employee for a given month.

    Aggregates:
        - days_present: Physically attended office (status == 'PRESENT').
        - work_from_home: Remotely attended work (status == 'WFH').
        - absent_days: Full days absent with loss of pay (status == 'ABSENT_LOP').
        - half_day_unpaid: Half day unpaid absences (status == 'HALF_DAY_UNPAID').
        - paid_leave_days: Approved paid leave days (status == 'PAID_LEAVE').
        - late_days: Days flagged with late arrival (late_flag == 'Y').
        - overtime_hours: Cumulative overtime hours worked.
        - missing_checkout_count: Rows flagged with MISSING_CHECKOUT.
        - loss_of_pay_days: Total loss of pay days for payroll deduction.

    Args:
        employee_id: Unique identifier of the employee (e.g. 'EMP-0002').
        month: Target month as 'YYYY-MM' (e.g. '2025-04') or date object.
        database_session: Active SQLAlchemy database session.

    Returns:
        Dictionary containing verified monthly attendance metrics.
    """
    sanitized_emp_id = employee_id.strip()

    # 1. Verify employee existence
    employee = database_session.get(Employee, sanitized_emp_id)
    if not employee:
        raise EmployeeNotFoundError(f"Employee '{sanitized_emp_id}' not found.")

    # 2. Determine month boundaries
    start_date, end_date, month_key = parse_month_boundaries(month)

    # 3. Query all attendance records for this employee within the target month
    query = (
        select(Attendance)
        .where(
            Attendance.employee_id == sanitized_emp_id,
            Attendance.attendance_date >= start_date,
            Attendance.attendance_date <= end_date,
        )
        .order_by(Attendance.attendance_date.asc())
    )
    records: List[Attendance] = list(database_session.scalars(query).all())

    # 4. Aggregate counts and hours
    days_present: int = 0
    work_from_home: int = 0
    absent_days: int = 0
    half_day_unpaid: int = 0
    paid_leave_days: int = 0
    late_days: int = 0
    overtime_hours_total = Decimal("0.00")
    missing_checkout_count: int = 0

    for record in records:
        status_upper = (record.status or "").strip().upper()

        if status_upper == "PRESENT":
            days_present += 1
        elif status_upper == "WFH":
            work_from_home += 1
        elif status_upper == "ABSENT_LOP":
            absent_days += 1
        elif status_upper == "HALF_DAY_UNPAID":
            half_day_unpaid += 1
        elif status_upper == "PAID_LEAVE":
            paid_leave_days += 1

        # Late arrival flag
        if str(record.late_flag).strip().upper() == "Y":
            late_days += 1

        # Overtime hours accumulation
        if record.overtime_hours is not None:
            overtime_hours_total += Decimal(str(record.overtime_hours))

        # Data quality flag (Missing checkout punch)
        if record.data_quality_flag and "MISSING_CHECKOUT" in str(record.data_quality_flag).upper():
            missing_checkout_count += 1

    # 5. Compute derived payroll metrics:
    # Loss of Pay (LOP) = absent_days (1.0 each) + half_day_unpaid (0.5 each)
    loss_of_pay_days = Decimal(str(absent_days)) + (Decimal("0.5") * Decimal(str(half_day_unpaid)))

    # Total days attended / accounted
    total_effective_worked_days = (
        Decimal(str(days_present))
        + Decimal(str(work_from_home))
        + Decimal(str(paid_leave_days))
        + (Decimal("0.5") * Decimal(str(half_day_unpaid)))
    )

    return {
        "employee_id": sanitized_emp_id,
        "employee_name": employee.full_name,
        "month": month_key,
        "month_start": start_date,
        "month_end": end_date,
        "total_logged_days": len(records),
        "days_present": days_present,
        "work_from_home": work_from_home,
        "absent_days": absent_days,
        "half_day_unpaid": half_day_unpaid,
        "paid_leave_days": paid_leave_days,
        "late_days": late_days,
        "overtime_hours": float(overtime_hours_total),
        "missing_checkout_count": missing_checkout_count,
        "loss_of_pay_days": float(loss_of_pay_days),
        "total_effective_worked_days": float(total_effective_worked_days),
    }
