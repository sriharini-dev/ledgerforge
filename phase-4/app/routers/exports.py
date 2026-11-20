from datetime import date, datetime
from typing import Any, Optional
from fastapi import APIRouter, Depends, Query, Response, status
from fastapi.responses import StreamingResponse

from app.core.auth_guard import require_role
from app.services.export_service import (
    ExportService,
    EMPLOYEE_EXPORT_FIELDS,
    PAYROLL_EXPORT_FIELDS,
    LEDGER_EXPORT_FIELDS,
)

exports_router = APIRouter(
    prefix="/exports",
    tags=["Data Exports & Streaming"],
)

_export_service = ExportService()


@exports_router.get(
    "/employees",
    summary="Export Employees Data (CSV / Excel Streaming)",
    description="Export employee master records with optional department, employment status, and hire date filtering. Supports large-dataset streaming.",
)
def export_employees(
    format: str = Query("csv", pattern="^(csv|xlsx)$", description="Export format: 'csv' or 'xlsx'"),
    department_id: Optional[str] = Query(None, description="Filter by department ID (e.g. DEP-ENG)"),
    employment_status: Optional[str] = Query(None, description="Filter by status (e.g. Active, Resigned)"),
    hire_date_start: Optional[date] = Query(None, description="Hire date start boundary (YYYY-MM-DD)"),
    hire_date_end: Optional[date] = Query(None, description="Hire date end boundary (YYYY-MM-DD)"),
    current_user: Any = Depends(require_role(["ADMIN", "HR"])),
):
    data = _export_service.fetch_employees_data(
        department_id=department_id,
        employment_status=employment_status,
        hire_date_start=hire_date_start,
        hire_date_end=hire_date_end,
    )
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")

    if format == "xlsx":
        excel_buffer = _export_service.build_excel_workbook(
            data=data,
            fieldnames=EMPLOYEE_EXPORT_FIELDS,
            sheet_title="Employees",
        )
        filename = f"employees_export_{timestamp}.xlsx"
        return Response(
            content=excel_buffer.getvalue(),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )

    # Default CSV streaming
    filename = f"employees_export_{timestamp}.csv"
    generator = _export_service.stream_csv_chunks(
        data=data,
        fieldnames=EMPLOYEE_EXPORT_FIELDS,
    )
    return StreamingResponse(
        generator,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@exports_router.get(
    "/payroll",
    summary="Export Payroll Items (CSV / Excel Streaming)",
    description="Export detailed payroll line items across runs and periods with comprehensive salary breakups, statutory deductions, and employer costs.",
)
def export_payroll(
    format: str = Query("csv", pattern="^(csv|xlsx)$", description="Export format: 'csv' or 'xlsx'"),
    start_date: Optional[date] = Query(None, description="Payroll period start boundary (YYYY-MM-DD)"),
    end_date: Optional[date] = Query(None, description="Payroll period end boundary (YYYY-MM-DD)"),
    month: Optional[str] = Query(None, pattern="^(\\d{4}-\\d{2})?$", description="Target calendar month (YYYY-MM, e.g. 2025-04)"),
    run_id: Optional[str] = Query(None, description="Specific payroll run identifier"),
    department_id: Optional[str] = Query(None, description="Filter by employee department code"),
    status: Optional[str] = Query(None, description="Filter by run status (e.g. APPROVED, POSTED)"),
    current_user: Any = Depends(require_role(["ADMIN", "HR"])),
):
    data = _export_service.fetch_payroll_data(
        start_date=start_date,
        end_date=end_date,
        month=month,
        run_id=run_id,
        department_id=department_id,
        status=status,
    )
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")

    if format == "xlsx":
        excel_buffer = _export_service.build_excel_workbook(
            data=data,
            fieldnames=PAYROLL_EXPORT_FIELDS,
            sheet_title="Payroll",
        )
        filename = f"payroll_export_{timestamp}.xlsx"
        return Response(
            content=excel_buffer.getvalue(),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )

    filename = f"payroll_export_{timestamp}.csv"
    generator = _export_service.stream_csv_chunks(
        data=data,
        fieldnames=PAYROLL_EXPORT_FIELDS,
    )
    return StreamingResponse(
        generator,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@exports_router.get(
    "/ledger",
    summary="Export General Ledger Journal Entries and Lines (CSV / Excel)",
    description="Export full double-entry general ledger journal entries and lines with account mapping and balanced debit/credit values.",
)
def export_ledger(
    format: str = Query("csv", pattern="^(csv|xlsx)$", description="Export format: 'csv' or 'xlsx'"),
    start_date: Optional[date] = Query(None, description="Entry start date boundary (YYYY-MM-DD)"),
    end_date: Optional[date] = Query(None, description="Entry end date boundary (YYYY-MM-DD)"),
    account_code: Optional[int] = Query(None, description="Filter by chart of accounts code (e.g. 1010, 5010)"),
    source_type: Optional[str] = Query(None, description="Source subsystem filter (e.g. PAYROLL, EXPENSE, INVOICE)"),
    status: Optional[str] = Query(None, description="Journal status filter (e.g. POSTED, REVERSED)"),
    current_user: Any = Depends(require_role(["ADMIN", "HR"])),
):
    data = _export_service.fetch_ledger_data(
        start_date=start_date,
        end_date=end_date,
        account_code=account_code,
        source_type=source_type,
        status=status,
    )
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")

    if format == "xlsx":
        excel_buffer = _export_service.build_excel_workbook(
            data=data,
            fieldnames=LEDGER_EXPORT_FIELDS,
            sheet_title="General_Ledger",
        )
        filename = f"ledger_export_{timestamp}.xlsx"
        return Response(
            content=excel_buffer.getvalue(),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )

    filename = f"ledger_export_{timestamp}.csv"
    generator = _export_service.stream_csv_chunks(
        data=data,
        fieldnames=LEDGER_EXPORT_FIELDS,
    )
    return StreamingResponse(
        generator,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
