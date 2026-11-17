from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Optional, Any

from app.database import get_database_session
from app.models.payroll_run import PayrollRun
from app.services.payroll_run_service import (
    PayrollRunService,
    PayrollRunNotFoundError,
    InvalidPayrollRunStatusException,
    DuplicatePayrollPostingException,
    UnprocessedPayrollRunException,
    CannotReverseUnpostedRunException,
    RunAlreadyReversedException,
)
from app.schemas.payroll_run_schema import (
    PayrollRunApproveRequestSchema,
    PayrollRunReverseRequestSchema,
    PayrollRunResponseSchema,
)
from app.core.auth_guard import require_role
from app.services.job_service import BackgroundJobService

payroll_runs_router = APIRouter(prefix="/payroll-runs", tags=["Payroll Runs & Ledger Automation"])


@payroll_runs_router.post(
    "/{payroll_month}/draft",
    response_model=PayrollRunResponseSchema,
    status_code=status.HTTP_201_CREATED,
    summary="1. Initialize Draft Payroll Run for a Month"
)
def create_draft(
    payroll_month: str,
    run_by: str = "HR_ADMIN",
    session: Session = Depends(get_database_session),
    current_user: Any = Depends(require_role(["ADMIN", "HR"])),
):
    service = PayrollRunService(database_session=session)
    try:
        return service.create_draft_run(payroll_month=payroll_month, run_by=run_by)
    except InvalidPayrollRunStatusException as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@payroll_runs_router.post(
    "/{payroll_month}/process",
    response_model=PayrollRunResponseSchema,
    summary="2. Process Monthly Payroll for All Employees (Calls Task 7 Engine)"
)
def process_run(
    payroll_month: str,
    run_by: str = "HR_ADMIN",
    session: Session = Depends(get_database_session),
    current_user: Any = Depends(require_role(["ADMIN", "HR"])),
):
    service = PayrollRunService(database_session=session)
    try:
        return service.process_payroll_run(payroll_month=payroll_month, run_by=run_by)
    except InvalidPayrollRunStatusException as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except (FileNotFoundError, ValueError) as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@payroll_runs_router.post(
    "/{payroll_month}/approve-and-post",
    response_model=PayrollRunResponseSchema,
    summary="3. Approve and Post One Journal Entry to Ledger (Idempotent: Double Click Safe)"
)
def approve_and_post(
    payroll_month: str,
    payload: Optional[PayrollRunApproveRequestSchema] = None,
    session: Session = Depends(get_database_session),
    current_user: Any = Depends(require_role(["ADMIN", "HR"])),
):
    approver_id = payload.approver_id if payload else "MGR-0099"
    idempotency_key = payload.idempotency_key if payload else None

    service = PayrollRunService(database_session=session)
    try:
        return service.approve_and_post_to_ledger(
            payroll_month=payroll_month,
            approver_id=approver_id,
            idempotency_key=idempotency_key,
        )
    except PayrollRunNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except UnprocessedPayrollRunException as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except DuplicatePayrollPostingException as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e)
        )


@payroll_runs_router.post(
    "/{payroll_month}/reverse",
    response_model=PayrollRunResponseSchema,
    summary="4. Reverse a Posted Payroll Run and Its Ledger Entry"
)
def reverse_run(
    payroll_month: str,
    payload: PayrollRunReverseRequestSchema,
    session: Session = Depends(get_database_session),
    current_user: Any = Depends(require_role(["ADMIN"])),
):
    service = PayrollRunService(database_session=session)
    try:
        return service.reverse_payroll_run(
            payroll_month=payroll_month,
            reversal_reason=payload.reversal_reason,
            operator_id=payload.operator_id,
        )
    except PayrollRunNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except CannotReverseUnpostedRunException as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except RunAlreadyReversedException as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))


@payroll_runs_router.get(
    "/{payroll_month}",
    response_model=PayrollRunResponseSchema,
    summary="5. Get Details and Status of a Monthly Payroll Run"
)
def get_run(
    payroll_month: str,
    session: Session = Depends(get_database_session),
    current_user: Any = Depends(require_role(["ADMIN", "HR"])),
):
    run_id = f"PR-{payroll_month}"
    run = session.query(PayrollRun).filter(PayrollRun.run_id == run_id).first()
    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Payroll run '{run_id}' not found."
        )
    return run


@payroll_runs_router.post(
    "/bulk-18-months/async",
    status_code=status.HTTP_202_ACCEPTED,
    summary="6. Trigger 18-Month Payroll Bulk Run as Background Job"
)
def trigger_bulk_18_months_async(
    operator_id: str = "HR_ADMIN",
    current_user: Any = Depends(require_role(["ADMIN", "HR"])),
):
    job_id = BackgroundJobService.create_18_month_payroll_job(operator_id=operator_id)
    return {
        "job_id": job_id,
        "status": "ACCEPTED",
        "message": "18-month payroll bulk calculation queued in background.",
        "progress_url": f"/api/v1/payroll-runs/jobs/{job_id}/progress"
    }


@payroll_runs_router.get(
    "/jobs/{job_id}/progress",
    summary="7. Get Background Payroll Job Live Progress"
)
def get_bulk_payroll_job_progress(
    job_id: str,
    current_user: Any = Depends(require_role(["ADMIN", "HR"])),
):
    progress = BackgroundJobService.get_job_progress(job_id=job_id)
    if not progress:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job '{job_id}' not found."
        )
    return progress