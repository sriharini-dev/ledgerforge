
from datetime import date, timedelta
from decimal import Decimal
from typing import Any, Dict, List, Optional, Set, Tuple
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.employee import Employee
from app.models.holiday import Holiday
from app.models.leave import LeaveBalance, LeaveRequest, LeaveType


class LeaveServiceError(Exception):
    pass


class EmployeeNotFoundError(LeaveServiceError):
    pass


class InvalidDateRangeError(LeaveServiceError):
    pass


class ZeroWorkingDaysError(LeaveServiceError):
    pass


class LeaveTypeNotFoundError(LeaveServiceError):
    pass


class LeaveBalanceNotFoundError(LeaveServiceError):
    pass


class InsufficientLeaveBalanceError(LeaveServiceError):
    pass


class InvalidLeaveRequestStateError(LeaveServiceError):
    pass


def compute_financial_year(target_date: date) -> str:
    if target_date.month >= 4:
        start_year = target_date.year
        end_short = str(start_year + 1)[-2:]
    else:
        start_year = target_date.year - 1
        end_short = str(start_year + 1)[-2:]
    return f"FY{start_year}-{end_short}"


def generate_next_leave_request_id(database_session: Session) -> str:
    max_id_subquery = select(func.max(LeaveRequest.leave_request_id))
    max_id_str: Optional[str] = database_session.scalar(max_id_subquery)

    if not max_id_str or not max_id_str.startswith("LR-"):
        return "LR-000001"

    try:
        numeric_part = int(max_id_str.split("-")[1])
        next_numeric = numeric_part + 1
        return f"LR-{next_numeric:06d}"
    except (IndexError, ValueError):
        import uuid
        return f"LR-{uuid.uuid4().hex[:6].upper()}"


def calculate_working_days(
    start_date: date,
    end_date: date,
    database_session: Session,
) -> Tuple[Decimal, List[date], List[date]]:
    if start_date > end_date:
        raise InvalidDateRangeError(
            f"start_date ({start_date}) cannot be later than end_date ({end_date})."
        )

    holiday_query = select(Holiday.holiday_date).where(
        Holiday.holiday_date >= start_date,
        Holiday.holiday_date <= end_date,
    )
    declared_holidays: Set[date] = set(database_session.scalars(holiday_query).all())

    net_working_days: int = 0
    skipped_weekends: List[date] = []
    skipped_holidays: List[date] = []

    current_date = start_date
    one_day = timedelta(days=1)

    while current_date <= end_date:
        if current_date.weekday() in (5, 6):
            skipped_weekends.append(current_date)
        elif current_date in declared_holidays:
            skipped_holidays.append(current_date)
        else:
            net_working_days += 1

        current_date += one_day

    return Decimal(str(net_working_days)), skipped_weekends, skipped_holidays


def get_leave_balance(
    employee_id: str,
    financial_year: str,
    database_session: Session,
) -> Optional[LeaveBalance]:
    sanitized_emp_id = employee_id.strip()
    query = select(LeaveBalance).where(
        LeaveBalance.employee_id == sanitized_emp_id,
        LeaveBalance.financial_year == financial_year.strip(),
    )
    return database_session.scalar(query)


def get_available_balance_for_type(
    leave_balance: LeaveBalance,
    leave_type_code: str,
) -> Decimal:
    code = leave_type_code.strip().upper()
    if code == "CL":
        return leave_balance.cl_balance
    elif code == "SL":
        return leave_balance.sl_balance
    elif code == "EL":
        return leave_balance.el_balance
    else:
        return Decimal("0.0")


def apply_leave(
    employee_id: str,
    leave_type_code: str,
    start_date: date,
    end_date: date,
    reason: Optional[str],
    database_session: Session,
    auto_reject_if_insufficient: bool = False,
    is_half_day: bool = False,
    half_day_session: Optional[str] = None,
) -> LeaveRequest:
    sanitized_emp_id = employee_id.strip()
    sanitized_type_code = leave_type_code.strip().upper()

    employee = database_session.get(Employee, sanitized_emp_id)
    if not employee:
        raise EmployeeNotFoundError(f"Employee '{sanitized_emp_id}' not found.")

    leave_type = database_session.get(LeaveType, sanitized_type_code)
    if not leave_type:
        raise LeaveTypeNotFoundError(f"Leave type '{sanitized_type_code}' does not exist.")

    if is_half_day:
        if start_date != end_date:
            raise InvalidDateRangeError("Half-day leave must start and end on the exact same date.")
        session_code = (half_day_session or "FIRST_HALF").strip().upper()
        if session_code not in ("FIRST_HALF", "SECOND_HALF"):
            session_code = "FIRST_HALF"
        half_day_session = session_code

        net_full, _, _ = calculate_working_days(start_date, end_date, database_session)
        if net_full <= Decimal("0.0"):
            raise ZeroWorkingDaysError(
                f"Requested half-day leave on {start_date} falls on a weekend or company holiday."
            )
        net_days = Decimal("0.5")
    else:
        net_days, _, _ = calculate_working_days(start_date, end_date, database_session)
        if net_days <= Decimal("0.0"):
            raise ZeroWorkingDaysError(
                f"Requested leave from {start_date} to {end_date} has 0 working days "
                f"(dates fall entirely on weekends or declared company holidays)."
            )

    fy = compute_financial_year(start_date)
    balance = get_leave_balance(sanitized_emp_id, fy, database_session)
    if not balance:
        raise LeaveBalanceNotFoundError(
            f"No leave balance ledger found for employee '{sanitized_emp_id}' in {fy}."
        )

    available_balance = get_available_balance_for_type(balance, sanitized_type_code)
    new_request_id = generate_next_leave_request_id(database_session)

    if available_balance < net_days:
        if auto_reject_if_insufficient:
            rejection_note = (
                f"Auto-Rejected: Insufficient {sanitized_type_code} balance "
                f"(Required: {net_days}, Available: {available_balance})."
            )
            combined_reason = f"{reason or ''} [{rejection_note}]".strip()
            rejected_request = LeaveRequest(
                leave_request_id=new_request_id,
                employee_id=sanitized_emp_id,
                leave_type_code=sanitized_type_code,
                start_date=start_date,
                end_date=end_date,
                days=net_days,
                reason=combined_reason,
                status="Rejected",
                applied_on=date.today(),
                approver_id=None,
                decided_on=date.today(),
                is_half_day=is_half_day,
                half_day_session=half_day_session,
            )
            database_session.add(rejected_request)
            database_session.commit()
            database_session.refresh(rejected_request)
            return rejected_request
        else:
            raise InsufficientLeaveBalanceError(
                f"Insufficient {sanitized_type_code} leave balance for employee '{sanitized_emp_id}'. "
                f"Requested: {net_days} day(s), Available: {available_balance} day(s)."
            )

    balance.pending_days = balance.pending_days + net_days

    leave_request = LeaveRequest(
        leave_request_id=new_request_id,
        employee_id=sanitized_emp_id,
        leave_type_code=sanitized_type_code,
        start_date=start_date,
        end_date=end_date,
        days=net_days,
        reason=reason.strip() if reason else None,
        status="Pending",
        applied_on=date.today(),
        approver_id=None,
        decided_on=None,
        is_half_day=is_half_day,
        half_day_session=half_day_session,
    )

    database_session.add(leave_request)
    database_session.commit()
    database_session.refresh(leave_request)
    return leave_request


def approve_leave(
    leave_request_id: str,
    approver_id: str,
    database_session: Session,
) -> LeaveRequest:
    sanitized_req_id = leave_request_id.strip()
    leave_request = database_session.get(LeaveRequest, sanitized_req_id)
    if not leave_request:
        raise LeaveServiceError(f"Leave request '{sanitized_req_id}' not found.")

    if leave_request.status.lower() != "pending":
        raise InvalidLeaveRequestStateError(
            f"Cannot approve leave request '{sanitized_req_id}': "
            f"current status is '{leave_request.status}', expected 'Pending'."
        )

    fy = compute_financial_year(leave_request.start_date)
    balance = get_leave_balance(leave_request.employee_id, fy, database_session)
    if not balance:
        raise LeaveBalanceNotFoundError(
            f"No leave balance ledger found for employee '{leave_request.employee_id}' in {fy}."
        )

    days = leave_request.days
    code = leave_request.leave_type_code.upper()

    if code == "CL":
        balance.cl_used = balance.cl_used + days
        balance.cl_balance = balance.cl_balance - days
    elif code == "SL":
        balance.sl_used = balance.sl_used + days
        balance.sl_balance = balance.sl_balance - days
    elif code == "EL":
        balance.el_used_fy = balance.el_used_fy + days
        balance.el_balance = balance.el_balance - days

    balance.pending_days = max(Decimal("0.0"), balance.pending_days - days)

    leave_request.status = "Approved"
    leave_request.approver_id = approver_id.strip()
    leave_request.decided_on = date.today()

    database_session.commit()
    database_session.refresh(leave_request)
    return leave_request


def reject_leave(
    leave_request_id: str,
    approver_id: str,
    rejection_reason: Optional[str],
    database_session: Session,
) -> LeaveRequest:
    sanitized_req_id = leave_request_id.strip()
    leave_request = database_session.get(LeaveRequest, sanitized_req_id)
    if not leave_request:
        raise LeaveServiceError(f"Leave request '{sanitized_req_id}' not found.")

    if leave_request.status.lower() != "pending":
        raise InvalidLeaveRequestStateError(
            f"Cannot reject leave request '{sanitized_req_id}': "
            f"current status is '{leave_request.status}', expected 'Pending'."
        )

    fy = compute_financial_year(leave_request.start_date)
    balance = get_leave_balance(leave_request.employee_id, fy, database_session)
    if balance:
        balance.pending_days = max(Decimal("0.0"), balance.pending_days - leave_request.days)

    leave_request.status = "Rejected"
    leave_request.approver_id = approver_id.strip()
    leave_request.decided_on = date.today()

    if rejection_reason and rejection_reason.strip():
        existing_reason = leave_request.reason or ""
        leave_request.reason = f"{existing_reason} [Rejection Reason: {rejection_reason.strip()}]".strip()

    database_session.commit()
    database_session.refresh(leave_request)
    return leave_request
