
import calendar
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple, Union
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.employee import Employee
from app.models.attendance import Attendance


class AttendanceServiceError(Exception):
    pass


class EmployeeNotFoundError(AttendanceServiceError):
    pass


class InvalidMonthFormatError(AttendanceServiceError):
    pass


def parse_month_boundaries(month_input: Union[str, date, datetime]) -> Tuple[date, date, str]:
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


def extract_late_days_metrics(records: List[Attendance]) -> Dict[str, Any]:
    late_dates: List[str] = []
    for record in records:
        if str(record.late_flag).strip().upper() == "Y":
            late_dates.append(record.attendance_date.strftime("%Y-%m-%d"))

    return {
        "late_days_count": len(late_dates),
        "late_dates": late_dates,
    }


def extract_overtime_metrics(records: List[Attendance]) -> Dict[str, Any]:
    total_hours = Decimal("0.00")
    overtime_dates: List[str] = []

    for record in records:
        if record.overtime_hours is not None and Decimal(str(record.overtime_hours)) > Decimal("0.00"):
            total_hours += Decimal(str(record.overtime_hours))
            overtime_dates.append(record.attendance_date.strftime("%Y-%m-%d"))

    return {
        "overtime_hours_total": float(total_hours),
        "overtime_days_count": len(overtime_dates),
        "overtime_dates": overtime_dates,
    }


def extract_missing_checkout_metrics(records: List[Attendance]) -> Dict[str, Any]:
    missing_dates: List[str] = []

    for record in records:
        is_flagged = bool(
            record.data_quality_flag and "MISSING_CHECKOUT" in str(record.data_quality_flag).upper()
        )
        is_missing_time = bool(record.check_in and not record.check_out)

        if is_flagged or is_missing_time:
            missing_dates.append(record.attendance_date.strftime("%Y-%m-%d"))

    return {
        "missing_checkout_count": len(missing_dates),
        "missing_checkout_dates": missing_dates,
        "resolution_policy": (
            "Credited as standard 8.0 hours worked (Full Day Present); "
            "Overtime locked to 0.0 pending manager review."
        ),
    }


def monthly_summary(
    employee_id: str,
    month: Union[str, date, datetime],
    database_session: Session,
) -> Dict[str, Any]:
    sanitized_emp_id = employee_id.strip()

    employee = database_session.get(Employee, sanitized_emp_id)
    if not employee:
        raise EmployeeNotFoundError(f"Employee '{sanitized_emp_id}' not found.")

    start_date, end_date, month_key = parse_month_boundaries(month)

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

    days_present: int = 0
    work_from_home: int = 0
    absent_days: int = 0
    half_day_unpaid: int = 0
    paid_leave_days: int = 0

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

    late_metrics = extract_late_days_metrics(records)
    overtime_metrics = extract_overtime_metrics(records)
    missing_checkout_metrics = extract_missing_checkout_metrics(records)

    loss_of_pay_days = Decimal(str(absent_days)) + (Decimal("0.5") * Decimal(str(half_day_unpaid)))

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
        "late_days": late_metrics["late_days_count"],
        "late_dates": late_metrics["late_dates"],
        "overtime_hours": overtime_metrics["overtime_hours_total"],
        "overtime_days_count": overtime_metrics["overtime_days_count"],
        "missing_checkout_count": missing_checkout_metrics["missing_checkout_count"],
        "missing_checkout_dates": missing_checkout_metrics["missing_checkout_dates"],
        "loss_of_pay_days": float(loss_of_pay_days),
        "total_effective_worked_days": float(total_effective_worked_days),
        "missing_checkout_policy": missing_checkout_metrics["resolution_policy"],
    }
