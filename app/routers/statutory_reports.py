from typing import Any
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_database_session
from app.core.auth_guard import require_role
from app.services.statutory_report_service import (
    StatutoryReportService,
    StatutoryReportNotFoundError,
)

statutory_reports_router = APIRouter(
    prefix="/reports/statutory",
    tags=["Statutory Reports & Regulatory Filings"]
)


@statutory_reports_router.get(
    "/pf",
    summary="Generate Monthly Provident Fund (PF) Return",
)
def get_pf_report(
    payroll_month: str = Query(..., description="Payroll period in YYYY-MM format, e.g., 2025-04"),
    session: Session = Depends(get_database_session),
    current_user: Any = Depends(require_role(["ADMIN", "HR"])),
):
    service = StatutoryReportService(session)
    try:
        return service.generate_pf_report(payroll_month)
    except StatutoryReportNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@statutory_reports_router.get(
    "/esi",
    summary="Generate Monthly Employee State Insurance (ESI) Return",
)
def get_esi_report(
    payroll_month: str = Query(..., description="Payroll period in YYYY-MM format, e.g., 2025-04"),
    session: Session = Depends(get_database_session),
    current_user: Any = Depends(require_role(["ADMIN", "HR"])),
):
    service = StatutoryReportService(session)
    try:
        return service.generate_esi_report(payroll_month)
    except StatutoryReportNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@statutory_reports_router.get(
    "/tds",
    summary="Generate Monthly Tax Deducted at Source (TDS) Return (Form 24Q)",
)
def get_tds_report(
    payroll_month: str = Query(..., description="Payroll period in YYYY-MM format, e.g., 2025-04"),
    session: Session = Depends(get_database_session),
    current_user: Any = Depends(require_role(["ADMIN", "HR"])),
):
    service = StatutoryReportService(session)
    try:
        return service.generate_tds_report(payroll_month)
    except StatutoryReportNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@statutory_reports_router.get(
    "/summary",
    summary="Generate Master Statutory Compliance and Remittance Summary",
)
def get_statutory_summary(
    payroll_month: str = Query(..., description="Payroll period in YYYY-MM format, e.g., 2025-04"),
    session: Session = Depends(get_database_session),
    current_user: Any = Depends(require_role(["ADMIN", "HR"])),
):
    service = StatutoryReportService(session)
    try:
        return service.generate_statutory_summary_report(payroll_month)
    except StatutoryReportNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
