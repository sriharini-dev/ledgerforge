"""
FastAPI Router for Leave Management Endpoints.
Phase 2 - Task 6: Leave Application, Approval, and Balance APIs.
"""

from datetime import date
from decimal import Decimal
from typing import Any, Dict, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_database_session
from app.services.leave_service import (
    apply_leave,
    approve_leave,
    reject_leave,
    get_leave_balance,
    compute_financial_year,
    LeaveServiceError,
    EmployeeNotFoundError,
    LeaveTypeNotFoundError,
    LeaveBalanceNotFoundError,
    InsufficientLeaveBalanceError,
    ZeroWorkingDaysError,
    InvalidDateRangeError,
    InvalidLeaveRequestStateError,
)

leaves_router = APIRouter(tags=["Leaves"])


class LeaveApplicationRequest(BaseModel):
    employee_id: str = Field(..., json_schema_extra={"example": "EMP-0002"})
    leave_type_code: str = Field(..., description="CL, SL, or EL", json_schema_extra={"example": "CL"})
    start_date: date = Field(..., json_schema_extra={"example": "2026-05-05"})
    end_date: date = Field(..., json_schema_extra={"example": "2026-05-06"})
    reason: Optional[str] = Field(None, json_schema_extra={"example": "Personal work"})
    auto_reject_if_insufficient: bool = Field(False)


class LeaveActionRequest(BaseModel):
    approver_id: str = Field(..., json_schema_extra={"example": "EMP-0001"})
    rejection_reason: Optional[str] = Field(None, json_schema_extra={"example": "Operational requirements"})


@leaves_router.post("/leaves/apply", status_code=status.HTTP_201_CREATED)
def submit_leave_application(
    payload: LeaveApplicationRequest,
    database_session: Session = Depends(get_database_session),
) -> Dict[str, Any]:
    """
    Submits a new formal leave request.
    Calculates working days (skipping weekends & holidays) and validates available balance.
    """
    try:
        leave_request = apply_leave(
            employee_id=payload.employee_id,
            leave_type_code=payload.leave_type_code,
            start_date=payload.start_date,
            end_date=payload.end_date,
            reason=payload.reason,
            database_session=database_session,
            auto_reject_if_insufficient=payload.auto_reject_if_insufficient,
        )
        return {
            "message": "Leave application processed successfully",
            "leave_request_id": leave_request.leave_request_id,
            "employee_id": leave_request.employee_id,
            "leave_type_code": leave_request.leave_type_code,
            "days": float(leave_request.days),
            "status": leave_request.status,
            "applied_on": str(leave_request.applied_on),
        }
    except EmployeeNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except (LeaveTypeNotFoundError, LeaveBalanceNotFoundError) as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except (ZeroWorkingDaysError, InvalidDateRangeError) as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except InsufficientLeaveBalanceError as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e))


@leaves_router.post("/leaves/{leave_request_id}/approve")
def approve_leave_request(
    leave_request_id: str,
    payload: LeaveActionRequest,
    database_session: Session = Depends(get_database_session),
) -> Dict[str, Any]:
    """
    Approves a pending leave request and automatically updates the employee's leave balance.
    """
    try:
        updated_request = approve_leave(
            leave_request_id=leave_request_id,
            approver_id=payload.approver_id,
            database_session=database_session,
        )
        return {
            "message": "Leave request approved successfully",
            "leave_request_id": updated_request.leave_request_id,
            "status": updated_request.status,
            "approver_id": updated_request.approver_id,
            "decided_on": str(updated_request.decided_on),
        }
    except InvalidLeaveRequestStateError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except LeaveServiceError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@leaves_router.post("/leaves/{leave_request_id}/reject")
def reject_leave_request(
    leave_request_id: str,
    payload: LeaveActionRequest,
    database_session: Session = Depends(get_database_session),
) -> Dict[str, Any]:
    """
    Rejects a pending leave request and releases the held pending days back to the employee.
    """
    try:
        updated_request = reject_leave(
            leave_request_id=leave_request_id,
            approver_id=payload.approver_id,
            rejection_reason=payload.rejection_reason,
            database_session=database_session,
        )
        return {
            "message": "Leave request rejected",
            "leave_request_id": updated_request.leave_request_id,
            "status": updated_request.status,
            "approver_id": updated_request.approver_id,
            "decided_on": str(updated_request.decided_on),
            "reason": updated_request.reason,
        }
    except InvalidLeaveRequestStateError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except LeaveServiceError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@leaves_router.get("/employees/{employee_id}/leave-balance")
def get_employee_leave_balance(
    employee_id: str,
    financial_year: Optional[str] = Query(None, examples=["FY2026-27"]),
    database_session: Session = Depends(get_database_session),
) -> Dict[str, Any]:
    """
    Retrieves current leave balance (CL, SL, EL) and pending days for an employee.
    """
    target_fy = financial_year or compute_financial_year(date.today())
    balance = get_leave_balance(employee_id, target_fy, database_session)
    if not balance:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Leave balance not found for employee '{employee_id}' in {target_fy}.",
        )
    return {
        "employee_id": balance.employee_id,
        "financial_year": balance.financial_year,
        "as_of_date": str(balance.as_of_date),
        "cl_balance": float(balance.cl_balance),
        "cl_used": float(balance.cl_used),
        "sl_balance": float(balance.sl_balance),
        "sl_used": float(balance.sl_used),
        "el_balance": float(balance.el_balance),
        "el_used_fy": float(balance.el_used_fy),
        "pending_days": float(balance.pending_days),
        "total_available_paid_leave": float(balance.total_available_paid_leave),
    }
