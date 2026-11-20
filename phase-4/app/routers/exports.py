from datetime import date, datetime
from typing import Any, Dict, Optional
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
    description="Export employee master records with optional department, employment status, hire date, and incremental change filtering. Supports large-dataset streaming.",
)
def export_employees(
    format: str = Query("csv", pattern="^(csv|xlsx)$", description="Export format: 'csv' or 'xlsx'"),
    department_id: Optional[str] = Query(None, description="Filter by department ID (e.g. D01)"),
    employment_status: Optional[str] = Query(None, description="Filter by status (e.g. Active, Resigned)"),
    hire_date_start: Optional[date] = Query(None, description="Hire date start boundary (YYYY-MM-DD)"),
    hire_date_end: Optional[date] = Query(None, description="Hire date end boundary (YYYY-MM-DD)"),
    since: Optional[datetime] = Query(None, description="Incremental sync filter: return records created or modified since this timestamp (ISO 8601)"),
    current_user: Any = Depends(require_role(["ADMIN", "HR"])),
):
    data = _export_service.fetch_employees_data(
        department_id=department_id,
        employment_status=employment_status,
        hire_date_start=hire_date_start,
        hire_date_end=hire_date_end,
        since=since,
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
    description="Export detailed payroll line items across runs and periods with comprehensive salary breakups, statutory deductions, and employer costs. Supports date and incremental filters.",
)
def export_payroll(
    format: str = Query("csv", pattern="^(csv|xlsx)$", description="Export format: 'csv' or 'xlsx'"),
    start_date: Optional[date] = Query(None, description="Payroll period start boundary (YYYY-MM-DD)"),
    end_date: Optional[date] = Query(None, description="Payroll period end boundary (YYYY-MM-DD)"),
    month: Optional[str] = Query(None, pattern="^(\\d{4}-\\d{2})?$", description="Target calendar month (YYYY-MM, e.g. 2025-04)"),
    run_id: Optional[str] = Query(None, description="Specific payroll run identifier"),
    department_id: Optional[str] = Query(None, description="Filter by employee department code"),
    status: Optional[str] = Query(None, description="Filter by run status (e.g. APPROVED, POSTED)"),
    since: Optional[datetime] = Query(None, description="Incremental sync filter: return records processed since this timestamp (ISO 8601)"),
    current_user: Any = Depends(require_role(["ADMIN", "HR"])),
):
    data = _export_service.fetch_payroll_data(
        start_date=start_date,
        end_date=end_date,
        month=month,
        run_id=run_id,
        department_id=department_id,
        status=status,
        since=since,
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
    description="Export full double-entry general ledger journal entries and lines with account mapping, balanced debit/credit values, and incremental sync.",
)
def export_ledger(
    format: str = Query("csv", pattern="^(csv|xlsx)$", description="Export format: 'csv' or 'xlsx'"),
    start_date: Optional[date] = Query(None, description="Entry start date boundary (YYYY-MM-DD)"),
    end_date: Optional[date] = Query(None, description="Entry end date boundary (YYYY-MM-DD)"),
    account_code: Optional[int] = Query(None, description="Filter by chart of accounts code (e.g. 1100, 2001)"),
    source_type: Optional[str] = Query(None, description="Source subsystem filter (e.g. PAYROLL, EXPENSE, INVOICE)"),
    status: Optional[str] = Query(None, description="Journal status filter (e.g. POSTED, REVERSED)"),
    since: Optional[datetime] = Query(None, description="Incremental sync filter: return ledger entries posted since this timestamp (ISO 8601)"),
    current_user: Any = Depends(require_role(["ADMIN", "HR"])),
):
    data = _export_service.fetch_ledger_data(
        start_date=start_date,
        end_date=end_date,
        account_code=account_code,
        source_type=source_type,
        status=status,
        since=since,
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


@exports_router.get(
    "/incremental",
    summary="Incremental Data Export (Delta Changes Since Timestamp)",
    description="Returns records modified, created, or posted since a specific ISO 8601 timestamp across employees, payroll, and the general ledger. Supports JSON, CSV, and multi-sheet Excel formats.",
)
def export_incremental(
    since: datetime = Query(..., description="Timestamp boundary (ISO 8601, e.g. 2025-01-01T00:00:00Z) to extract delta changes since"),
    resource: str = Query("all", pattern="^(all|employees|payroll|ledger)$", description="Target resource to export: 'all', 'employees', 'payroll', or 'ledger'"),
    format: str = Query("json", pattern="^(json|csv|xlsx)$", description="Output format: 'json', 'csv', or 'xlsx'"),
    current_user: Any = Depends(require_role(["ADMIN", "HR"])),
):
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")

    if resource == "employees":
        data = _export_service.fetch_employees_data(since=since)
        if format == "json":
            return {"resource": "employees", "since": since.isoformat(), "count": len(data), "data": data}
        if format == "xlsx":
            buf = _export_service.build_excel_workbook(data, EMPLOYEE_EXPORT_FIELDS, "Employees_Delta")
            return Response(
                content=buf.getvalue(),
                media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                headers={"Content-Disposition": f'attachment; filename="employees_incremental_{timestamp}.xlsx"'},
            )
        return StreamingResponse(
            _export_service.stream_csv_chunks(data, EMPLOYEE_EXPORT_FIELDS),
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="employees_incremental_{timestamp}.csv"'},
        )

    if resource == "payroll":
        data = _export_service.fetch_payroll_data(since=since)
        if format == "json":
            return {"resource": "payroll", "since": since.isoformat(), "count": len(data), "data": data}
        if format == "xlsx":
            buf = _export_service.build_excel_workbook(data, PAYROLL_EXPORT_FIELDS, "Payroll_Delta")
            return Response(
                content=buf.getvalue(),
                media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                headers={"Content-Disposition": f'attachment; filename="payroll_incremental_{timestamp}.xlsx"'},
            )
        return StreamingResponse(
            _export_service.stream_csv_chunks(data, PAYROLL_EXPORT_FIELDS),
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="payroll_incremental_{timestamp}.csv"'},
        )

    if resource == "ledger":
        data = _export_service.fetch_ledger_data(since=since)
        if format == "json":
            return {"resource": "ledger", "since": since.isoformat(), "count": len(data), "data": data}
        if format == "xlsx":
            buf = _export_service.build_excel_workbook(data, LEDGER_EXPORT_FIELDS, "Ledger_Delta")
            return Response(
                content=buf.getvalue(),
                media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                headers={"Content-Disposition": f'attachment; filename="ledger_incremental_{timestamp}.xlsx"'},
            )
        return StreamingResponse(
            _export_service.stream_csv_chunks(data, LEDGER_EXPORT_FIELDS),
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="ledger_incremental_{timestamp}.csv"'},
        )

    # resource == "all"
    summary = _export_service.fetch_incremental_summary(since=since)
    if format == "json":
        return summary

    if format == "xlsx":
        sheets_dict = {
            "Employees_Delta": {"data": summary["data"]["employees"], "fieldnames": EMPLOYEE_EXPORT_FIELDS},
            "Payroll_Delta": {"data": summary["data"]["payroll_items"], "fieldnames": PAYROLL_EXPORT_FIELDS},
            "Ledger_Delta": {"data": summary["data"]["ledger_lines"], "fieldnames": LEDGER_EXPORT_FIELDS},
        }
        buf = _export_service.build_multi_sheet_excel_workbook(sheets_dict)
        return Response(
            content=buf.getvalue(),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f'attachment; filename="full_incremental_{timestamp}.xlsx"'},
        )

    # For CSV with all resources, stream a unified report
    all_data = summary["data"]["payroll_items"]
    return StreamingResponse(
        _export_service.stream_csv_chunks(all_data, PAYROLL_EXPORT_FIELDS),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="incremental_payroll_items_{timestamp}.csv"'},
    )
