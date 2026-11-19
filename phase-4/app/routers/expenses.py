from datetime import date
from typing import Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_database_session
from app.services.expense_service import (
    ExpenseBillLifecycleService,
    UnapprovedBillPaymentException,
    SeparationOfDutiesViolationException,
    UnauthorizedApproverRoleException,
    InvalidExpenseStatusTransitionError,
    ExpenseBillNotFoundError,
    InvalidExpenseAmountException,
)
from app.services.duplicate_detector import DuplicateBillDetectorService
from app.services.spend_report_service import SpendReportService
from app.schemas.expense_schema import (
    ExpenseSubmissionSchema,
    ExpenseApprovalSchema,
    ExpensePaymentSchema,
    DuplicateCheckSchema,
)
from app.core.auth_guard import require_role
from typing import Any

expenses_router = APIRouter(prefix="/expenses", tags=["Expenses & Vendor Bills"])


@expenses_router.post(
    "/submit",
    summary="1. Submit a New Vendor Bill",
    status_code=status.HTTP_201_CREATED
)
def submit_bill(
    payload: ExpenseSubmissionSchema,
    session: Session = Depends(get_database_session),
    current_user: Any = Depends(require_role(["ADMIN", "HR", "EMPLOYEE"])),
):
    service = ExpenseBillLifecycleService(session)
    try:
        bill = service.submit_expense_bill(
            expense_id=payload.expense_id,
            vendor_id=payload.vendor_id,
            expense_date=payload.expense_date,
            due_date=payload.due_date,
            bill_reference=payload.bill_reference,
            category_account=payload.category_account,
            amount_excl_gst=payload.amount_excl_gst,
            gst_rate_percent=payload.gst_rate_percent,
            submitted_by=payload.submitted_by,
            description=payload.description,
            department_id=payload.department_id,
        )
        return {
            "message": "Bill successfully submitted",
            "expense_id": bill.expense_id,
            "status": bill.status,
            "total_amount": float(bill.total_amount),
            "submitted_by": bill.submitted_by,
        }
    except InvalidExpenseAmountException as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except KeyError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@expenses_router.post(
    "/{expense_id}/approve",
    summary="2. Approve a Submitted Bill (Manager Only & Separation of Duties Check)"
)
def approve_bill(
    expense_id: str,
    payload: ExpenseApprovalSchema,
    session: Session = Depends(get_database_session),
    current_user: Any = Depends(require_role(["ADMIN", "HR"])),
):
    service = ExpenseBillLifecycleService(session)
    try:
        bill = service.approve_expense_bill(
            expense_id=expense_id,
            approver_employee_id=payload.approver_employee_id,
        )
        return {
            "message": "Bill successfully approved",
            "expense_id": bill.expense_id,
            "status": bill.status,
            "approved_by": bill.approved_by,
        }
    except ExpenseBillNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except SeparationOfDutiesViolationException as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Separation of Duties Security Violation: {str(e)}"
        )
    except UnauthorizedApproverRoleException as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Manager Authorization Required: {str(e)}"
        )
    except InvalidExpenseStatusTransitionError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except KeyError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@expenses_router.post(
    "/{expense_id}/pay",
    summary="3. Disburse Payment for an Approved Bill (Quarantine Check)"
)
def pay_bill(
    expense_id: str,
    payload: ExpensePaymentSchema,
    session: Session = Depends(get_database_session),
    current_user: Any = Depends(require_role(["ADMIN", "HR"])),
):
    service = ExpenseBillLifecycleService(session)
    try:
        bill = service.pay_expense_bill(
            expense_id=expense_id,
            payment_date=payload.payment_date,
            payment_mode=payload.payment_mode,
        )
        return {
            "message": "Payment disbursed successfully",
            "expense_id": bill.expense_id,
            "status": bill.status,
            "paid_date": str(bill.paid_date),
            "payment_mode": bill.payment_mode,
        }
    except ExpenseBillNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except UnapprovedBillPaymentException as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Payment Quarantine Violation: {str(e)}"
        )


@expenses_router.post(
    "/check-duplicate",
    summary="4. Check Candidate Bill for Duplicates"
)
def check_duplicate(
    payload: DuplicateCheckSchema,
    session: Session = Depends(get_database_session),
    current_user: Any = Depends(require_role(["ADMIN", "HR"])),
):
    detector = DuplicateBillDetectorService(session)
    result = detector.check_for_duplicate(
        vendor_id=payload.vendor_id,
        bill_reference=payload.bill_reference,
        total_amount=payload.total_amount,
        expense_date=payload.expense_date,
    )
    if result.is_duplicate:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=result.to_dict()
        )
    return {
        "is_duplicate": False,
        "message": "Bill looks safe and unique."
    }


@expenses_router.get(
    "/reconciliation",
    summary="5. View Monthly Expense Reconciliation Table"
)
def view_reconciliation(
    session: Session = Depends(get_database_session),
    current_user: Any = Depends(require_role(["ADMIN", "HR"])),
):
    service = SpendReportService(session)
    return service.reconcile_monthly_totals_with_csv()

@expenses_router.get(
    "",
    summary="List expenses with pagination",
    status_code=status.HTTP_200_OK,
)
def list_expenses_paginated(
    page: int = 1,
    page_size: int = 20,
    status_filter: Optional[str] = None,
    session: Session = Depends(get_database_session),
    current_user: Any = Depends(require_role(["ADMIN", "HR", "EMPLOYEE"])),
):
    from app.models.expense import Expense
    offset = (page - 1) * page_size
    query = session.query(Expense)
    if status_filter:
        query = query.filter(Expense.status == status_filter)
    total_count = query.count()
    items = query.order_by(Expense.expense_date.desc()).offset(offset).limit(page_size).all()
    serialized = []
    for exp in items:
        serialized.append({
            "expense_id": exp.expense_id,
            "vendor_id": exp.vendor_id,
            "expense_date": str(exp.expense_date),
            "total_amount": float(exp.total_amount),
            "status": exp.status,
            "category_account": exp.category_account,
            "description": exp.description,
        })
    total_pages = (total_count + page_size - 1) // page_size if total_count > 0 else 1
    return {
        "items": serialized,
        "total_count": total_count,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
    }
