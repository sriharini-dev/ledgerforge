"""
Leave Engine Service Module for LedgerForge.
Phase 2 - Task 6: Leave Management and Workflow Engine.

Provides enterprise-grade, readable, and verbose functions for:
1. Working Day Calculation: Computes net working days by strictly skipping weekends (Sat/Sun) and declared public holidays.
2. Leave Application: Applies for leave, validates available entitlement, locks pending days, or auto-rejects for insufficient balance.
3. Leave Approval: Authorizes leave, releases pending hold, and accurately deducts from the employee's active leave balance.
4. Leave Rejection: Rejects leave and safely restores pending days to the employee's available pool.

---
ARCHITECTURAL DESIGN SKETCH: HALF-DAY LEAVE INTEGRATION
-------------------------------------------------------
If the company introduces half-day leaves, the design changes as follows:
1. Data Model Extension:
   - Add `half_day_session: Optional[str]` to `LeaveRequest` ('FIRST_HALF', 'SECOND_HALF', or None for full days).
   - In `leave_requests`, change column `days` to support increments of 0.5 (already Numeric(5, 1)).
   - In `attendance`, status can be 'HALF_DAY_PAID' or 'HALF_DAY_UNPAID', and `hours_worked` credited as ~4.0 hours.
2. Calculation Logic:
   - `calculate_working_days(..., half_day=True)` returns Decimal("0.5") if the single day is a valid working day.
3. Balance Deduction:
   - Balances (CL, SL, EL) deduct 0.5 increments without requiring new tables.
"""

from datetime import date, timedelta
from decimal import Decimal
from typing import Any, Dict, List, Optional, Set, Tuple
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.employee import Employee
from app.models.holiday import Holiday
from app.models.leave import LeaveBalance, LeaveRequest, LeaveType


# ==============================================================================
# CUSTOM LEAVE DOMAIN EXCEPTIONS
# ==============================================================================
class LeaveServiceError(Exception):
    """Base exception for all leave domain logic errors."""
    pass


class EmployeeNotFoundError(LeaveServiceError):
    """Raised when an employee record is not found."""
    pass


class InvalidDateRangeError(LeaveServiceError):
    """Raised when start_date is greater than end_date."""
    pass


class ZeroWorkingDaysError(LeaveServiceError):
    """Raised when the requested range falls exclusively on weekends or holidays."""
    pass


class LeaveTypeNotFoundError(LeaveServiceError):
    """Raised when the requested leave type code is invalid."""
    pass


class LeaveBalanceNotFoundError(LeaveServiceError):
    """Raised when no leave balance ledger entry exists for the employee and financial year."""
    pass


class InsufficientLeaveBalanceError(LeaveServiceError):
    """Raised when the employee does not have sufficient leave balance."""
    pass


class InvalidLeaveRequestStateError(LeaveServiceError):
    """Raised when attempting to approve/reject a request that is not in 'Pending' status."""
    pass


# ==============================================================================
# UTILITY HELPERS
# ==============================================================================
def compute_financial_year(target_date: date) -> str:
    """
    Computes the Indian Financial Year string (April 1 to March 31) for a calendar date.

    Example:
        2026-04-15 -> 'FY2026-27'
        2026-02-10 -> 'FY2025-26'
    """
    if target_date.month >= 4:
        start_year = target_date.year
        end_short = str(start_year + 1)[-2:]
    else:
        start_year = target_date.year - 1
        end_short = str(start_year + 1)[-2:]
    return f"FY{start_year}-{end_short}"


def generate_next_leave_request_id(database_session: Session) -> str:
    """
    Generates the next sequential unique leave request identifier (e.g. 'LR-003442').
    """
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


# ==============================================================================
# 1. WORKING DAYS CALCULATION (SKIPPING WEEKENDS AND PUBLIC HOLIDAYS)
# ==============================================================================
def calculate_working_days(
    start_date: date,
    end_date: date,
    database_session: Session,
) -> Tuple[Decimal, List[date], List[date]]:
    """
    Computes billable working days between start_date and end_date (inclusive).
    Strictly skips:
    1. Weekends: Saturday (weekday 5) and Sunday (weekday 6).
    2. Company Holidays: Any date present in the 'holidays' database table.

    Args:
        start_date: Starting calendar date.
        end_date: Ending calendar date.
        database_session: Active SQLAlchemy database session.

    Returns:
        Tuple containing:
        - net_working_days (Decimal)
        - skipped_weekends (List of date objects)
        - skipped_holidays (List of date objects)
    """
    if start_date > end_date:
        raise InvalidDateRangeError(
            f"start_date ({start_date}) cannot be later than end_date ({end_date})."
        )

    # Fetch declared holidays falling within the requested window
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
        # Check weekend: 5 = Saturday, 6 = Sunday
        if current_date.weekday() in (5, 6):
            skipped_weekends.append(current_date)
        elif current_date in declared_holidays:
            skipped_holidays.append(current_date)
        else:
            net_working_days += 1

        current_date += one_day

    return Decimal(str(net_working_days)), skipped_weekends, skipped_holidays


# ==============================================================================
# 2. LEAVE BALANCE RETRIEVAL
# ==============================================================================
def get_leave_balance(
    employee_id: str,
    financial_year: str,
    database_session: Session,
) -> Optional[LeaveBalance]:
    """
    Retrieves the leave balance ledger entry for an employee for a specific financial year.
    """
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
    """
    Returns the current available balance for a given leave type code (CL, SL, EL).
    """
    code = leave_type_code.strip().upper()
    if code == "CL":
        return leave_balance.cl_balance
    elif code == "SL":
        return leave_balance.sl_balance
    elif code == "EL":
        return leave_balance.el_balance
    else:
        # For other types without individual tracking columns, return 0
        return Decimal("0.0")


# ==============================================================================
# 3. APPLY LEAVE WORKFLOW
# ==============================================================================
def apply_leave(
    employee_id: str,
    leave_type_code: str,
    start_date: date,
    end_date: date,
    reason: Optional[str],
    database_session: Session,
    auto_reject_if_insufficient: bool = False,
) -> LeaveRequest:
    """
    Submits a new formal leave application.

    Workflow:
    1. Verifies employee exists in the database.
    2. Verifies leave_type_code is recognized.
    3. Calculates net working days (skipping weekends & holidays).
    4. Retrieves the employee's active leave balance for the applicable financial year.
    5. Checks if available balance is sufficient:
       - If insufficient and auto_reject_if_insufficient=True: creates request directly as 'Rejected'.
       - If insufficient and auto_reject_if_insufficient=False: raises InsufficientLeaveBalanceError.
    6. If sufficient: increments pending_days hold and creates request in 'Pending' status.
    """
    sanitized_emp_id = employee_id.strip()
    sanitized_type_code = leave_type_code.strip().upper()

    # 1. Verify employee
    employee = database_session.get(Employee, sanitized_emp_id)
    if not employee:
        raise EmployeeNotFoundError(f"Employee '{sanitized_emp_id}' not found.")

    # 2. Verify leave type
    leave_type = database_session.get(LeaveType, sanitized_type_code)
    if not leave_type:
        raise LeaveTypeNotFoundError(f"Leave type '{sanitized_type_code}' does not exist.")

    # 3. Calculate working days
    net_days, _, _ = calculate_working_days(start_date, end_date, database_session)
    if net_days <= Decimal("0.0"):
        raise ZeroWorkingDaysError(
            f"Requested leave from {start_date} to {end_date} has 0 working days "
            f"(dates fall entirely on weekends or declared company holidays)."
        )

    # 4. Determine financial year & fetch balance
    fy = compute_financial_year(start_date)
    balance = get_leave_balance(sanitized_emp_id, fy, database_session)
    if not balance:
        raise LeaveBalanceNotFoundError(
            f"No leave balance ledger found for employee '{sanitized_emp_id}' in {fy}."
        )

    # 5. Check balance
    available_balance = get_available_balance_for_type(balance, sanitized_type_code)
    new_request_id = generate_next_leave_request_id(database_session)

    if available_balance < net_days:
        if auto_reject_if_insufficient:
            # Create as Rejected directly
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

    # 6. Balance sufficient: Lock pending days and create Pending request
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
    )

    database_session.add(leave_request)
    database_session.commit()
    database_session.refresh(leave_request)
    return leave_request


# ==============================================================================
# 4. APPROVE LEAVE WORKFLOW
# ==============================================================================
def approve_leave(
    leave_request_id: str,
    approver_id: str,
    database_session: Session,
) -> LeaveRequest:
    """
    Approves a pending leave request and atomically updates the employee's leave balance.

    Actions:
    1. Verifies the request exists and is in 'Pending' status.
    2. Identifies the corresponding LeaveBalance.
    3. Releases the pending hold (pending_days -= days).
    4. Deducts the quota:
       - CL: cl_used += days, cl_balance -= days
       - SL: sl_used += days, sl_balance -= days
       - EL: el_used_fy += days, el_balance -= days
    5. Updates LeaveRequest status to 'Approved', records approver_id and decided_on date.
    """
    sanitized_req_id = leave_request_id.strip()
    leave_request = database_session.get(LeaveRequest, sanitized_req_id)
    if not leave_request:
        raise LeaveServiceError(f"Leave request '{sanitized_req_id}' not found.")

    if leave_request.status.lower() != "pending":
        raise InvalidLeaveRequestStateError(
            f"Cannot approve leave request '{sanitized_req_id}': "
            f"current status is '{leave_request.status}', expected 'Pending'."
        )

    # Fetch balance
    fy = compute_financial_year(leave_request.start_date)
    balance = get_leave_balance(leave_request.employee_id, fy, database_session)
    if not balance:
        raise LeaveBalanceNotFoundError(
            f"No leave balance ledger found for employee '{leave_request.employee_id}' in {fy}."
        )

    # Deduct days based on leave type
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

    # Release pending days lock
    balance.pending_days = max(Decimal("0.0"), balance.pending_days - days)

    # Mark request as Approved
    leave_request.status = "Approved"
    leave_request.approver_id = approver_id.strip()
    leave_request.decided_on = date.today()

    database_session.commit()
    database_session.refresh(leave_request)
    return leave_request


# ==============================================================================
# 5. REJECT LEAVE WORKFLOW
# ==============================================================================
def reject_leave(
    leave_request_id: str,
    approver_id: str,
    rejection_reason: Optional[str],
    database_session: Session,
) -> LeaveRequest:
    """
    Rejects a pending leave request and safely releases the locked pending days.

    Actions:
    1. Verifies the request exists and is in 'Pending' status.
    2. Identifies the corresponding LeaveBalance.
    3. Releases the pending hold (pending_days -= days) WITHOUT deducting the balance.
    4. Updates LeaveRequest status to 'Rejected', records approver_id, decided_on, and reason.
    """
    sanitized_req_id = leave_request_id.strip()
    leave_request = database_session.get(LeaveRequest, sanitized_req_id)
    if not leave_request:
        raise LeaveServiceError(f"Leave request '{sanitized_req_id}' not found.")

    if leave_request.status.lower() != "pending":
        raise InvalidLeaveRequestStateError(
            f"Cannot reject leave request '{sanitized_req_id}': "
            f"current status is '{leave_request.status}', expected 'Pending'."
        )

    # Release pending days lock from balance
    fy = compute_financial_year(leave_request.start_date)
    balance = get_leave_balance(leave_request.employee_id, fy, database_session)
    if balance:
        balance.pending_days = max(Decimal("0.0"), balance.pending_days - leave_request.days)

    # Mark request as Rejected
    leave_request.status = "Rejected"
    leave_request.approver_id = approver_id.strip()
    leave_request.decided_on = date.today()

    if rejection_reason and rejection_reason.strip():
        existing_reason = leave_request.reason or ""
        leave_request.reason = f"{existing_reason} [Rejection Reason: {rejection_reason.strip()}]".strip()

    database_session.commit()
    database_session.refresh(leave_request)
    return leave_request
