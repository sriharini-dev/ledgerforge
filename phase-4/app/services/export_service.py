import csv
import io
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Dict, Generator, List, Optional
try:
    import openpyxl
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
except ImportError:
    openpyxl = None
    Alignment = Border = Font = PatternFill = Side = get_column_letter = None
from sqlalchemy import select, and_, or_
from sqlalchemy.orm import Session

from app.database import DatabaseSessionFactory
from app.models.employee import Employee
from app.models.payroll_run import PayrollItem, PayrollRun
from app.services.ledger_service import DoubleEntryLedgerService


EMPLOYEE_EXPORT_FIELDS = [
    "employee_id",
    "first_name",
    "last_name",
    "full_name",
    "work_email",
    "gender",
    "date_of_birth",
    "hire_date",
    "exit_date",
    "employment_status",
    "employment_type",
    "department_id",
    "role_id",
    "manager_id",
    "work_location",
    "work_mode",
    "highest_education",
    "prior_experience_years",
    "pf_applicable",
    "esi_applicable",
    "notice_period_days",
    "created_at",
]

PAYROLL_EXPORT_FIELDS = [
    "payroll_item_id",
    "run_id",
    "period_start",
    "period_end",
    "employee_id",
    "department_id",
    "role_id",
    "calendar_days",
    "days_employed",
    "lop_days",
    "payable_days",
    "monthly_fixed_gross",
    "basic",
    "hra",
    "conveyance",
    "medical",
    "special_allowance",
    "earned_fixed_pay",
    "overtime_hours_paid",
    "overtime_pay",
    "variable_pay",
    "gross_pay",
    "pf_employee",
    "esi_employee",
    "professional_tax",
    "tds",
    "other_deductions",
    "total_deductions",
    "net_pay",
    "pf_employer",
    "esi_employer",
    "employer_cost",
    "calculation_note",
]

LEDGER_EXPORT_FIELDS = [
    "entry_id",
    "entry_date",
    "posting_period",
    "financial_year",
    "source_type",
    "source_id",
    "line_id",
    "line_no",
    "account_code",
    "account_name",
    "account_type",
    "debit",
    "credit",
    "cost_center_department_id",
    "description",
    "line_description",
    "status",
    "created_by",
    "created_at",
]


class ExportService:
    def __init__(self, ledger_service: Optional[DoubleEntryLedgerService] = None):
        self.ledger_service = ledger_service or DoubleEntryLedgerService()

    # -------------------------------------------------------------------------
    # EMPLOYEES DATA FETCHING
    # -------------------------------------------------------------------------
    def fetch_employees_data(
        self,
        department_id: Optional[str] = None,
        employment_status: Optional[str] = None,
        hire_date_start: Optional[date] = None,
        hire_date_end: Optional[date] = None,
        since: Optional[datetime] = None,
    ) -> List[Dict[str, Any]]:
        with DatabaseSessionFactory() as session:
            query = select(Employee)
            filters = []

            if department_id:
                filters.append(Employee.department_id == department_id.strip().upper())
            if employment_status:
                filters.append(Employee.employment_status.ilike(employment_status.strip()))
            if hire_date_start:
                filters.append(Employee.hire_date >= hire_date_start)
            if hire_date_end:
                filters.append(Employee.hire_date <= hire_date_end)
            if since:
                since_date = since.date() if isinstance(since, datetime) else since
                filters.append(
                    or_(
                        Employee.created_at >= since_date,
                        Employee.hire_date >= since_date,
                        and_(Employee.exit_date.isnot(None), Employee.exit_date >= since_date),
                    )
                )

            if filters:
                query = query.where(and_(*filters))

            query = query.order_by(Employee.employee_id.asc())
            employees = session.scalars(query).all()

            results = []
            for emp in employees:
                results.append({
                    "employee_id": emp.employee_id,
                    "first_name": emp.first_name,
                    "last_name": emp.last_name,
                    "full_name": emp.full_name,
                    "work_email": emp.work_email,
                    "gender": emp.gender,
                    "date_of_birth": emp.date_of_birth.isoformat() if emp.date_of_birth else "",
                    "hire_date": emp.hire_date.isoformat() if emp.hire_date else "",
                    "exit_date": emp.exit_date.isoformat() if emp.exit_date else "",
                    "employment_status": emp.employment_status,
                    "employment_type": emp.employment_type,
                    "department_id": emp.department_id,
                    "role_id": emp.role_id,
                    "manager_id": emp.manager_id or "",
                    "work_location": emp.work_location,
                    "work_mode": emp.work_mode,
                    "highest_education": emp.highest_education or "",
                    "prior_experience_years": float(emp.prior_experience_years) if emp.prior_experience_years is not None else "",
                    "pf_applicable": emp.pf_applicable,
                    "esi_applicable": emp.esi_applicable,
                    "notice_period_days": emp.notice_period_days,
                    "created_at": emp.created_at.isoformat() if emp.created_at else "",
                })
            return results

    # -------------------------------------------------------------------------
    # PAYROLL DATA FETCHING
    # -------------------------------------------------------------------------
    def fetch_payroll_data(
        self,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        month: Optional[str] = None,
        run_id: Optional[str] = None,
        department_id: Optional[str] = None,
        status: Optional[str] = None,
        since: Optional[datetime] = None,
    ) -> List[Dict[str, Any]]:
        with DatabaseSessionFactory() as session:
            query = select(PayrollItem).join(PayrollRun, PayrollItem.run_id == PayrollRun.run_id)
            filters = []

            if run_id:
                filters.append(PayrollItem.run_id == run_id)
            if department_id:
                filters.append(PayrollItem.department_id == department_id.strip().upper())
            if status:
                filters.append(PayrollRun.status.ilike(status.strip()))
            if start_date:
                filters.append(PayrollItem.period_start >= start_date)
            if end_date:
                filters.append(PayrollItem.period_end <= end_date)
            if month:
                # Expecting YYYY-MM
                try:
                    parts = month.strip().split("-")
                    year, mo = int(parts[0]), int(parts[1])
                    m_start = date(year, mo, 1)
                    if mo == 12:
                        m_end = date(year, 12, 31)
                    else:
                        import calendar
                        _, last_day = calendar.monthrange(year, mo)
                        m_end = date(year, mo, last_day)
                    filters.append(PayrollItem.period_start >= m_start)
                    filters.append(PayrollItem.period_end <= m_end)
                except Exception:
                    pass

            if since:
                filters.append(
                    or_(
                        PayrollRun.created_at >= since,
                        PayrollRun.approved_at >= since,
                    )
                )

            if filters:
                query = query.where(and_(*filters))

            query = query.order_by(PayrollItem.period_start.asc(), PayrollItem.payroll_item_id.asc())
            items = session.scalars(query).all()

            results = []
            for item in items:
                results.append({
                    "payroll_item_id": item.payroll_item_id,
                    "run_id": item.run_id,
                    "period_start": item.period_start.isoformat() if item.period_start else "",
                    "period_end": item.period_end.isoformat() if item.period_end else "",
                    "employee_id": item.employee_id,
                    "department_id": item.department_id or "",
                    "role_id": item.role_id or "",
                    "calendar_days": item.calendar_days,
                    "days_employed": item.days_employed,
                    "lop_days": float(item.lop_days) if item.lop_days is not None else 0.0,
                    "payable_days": float(item.payable_days) if item.payable_days is not None else 0.0,
                    "monthly_fixed_gross": float(item.monthly_fixed_gross) if item.monthly_fixed_gross is not None else 0.0,
                    "basic": float(item.basic) if item.basic is not None else 0.0,
                    "hra": float(item.hra) if item.hra is not None else 0.0,
                    "conveyance": float(item.conveyance) if item.conveyance is not None else 0.0,
                    "medical": float(item.medical) if item.medical is not None else 0.0,
                    "special_allowance": float(item.special_allowance) if item.special_allowance is not None else 0.0,
                    "earned_fixed_pay": float(item.earned_fixed_pay) if item.earned_fixed_pay is not None else 0.0,
                    "overtime_hours_paid": float(item.overtime_hours_paid) if item.overtime_hours_paid is not None else 0.0,
                    "overtime_pay": float(item.overtime_pay) if item.overtime_pay is not None else 0.0,
                    "variable_pay": float(item.variable_pay) if item.variable_pay is not None else 0.0,
                    "gross_pay": float(item.gross_pay) if item.gross_pay is not None else 0.0,
                    "pf_employee": float(item.pf_employee) if item.pf_employee is not None else 0.0,
                    "esi_employee": float(item.esi_employee) if item.esi_employee is not None else 0.0,
                    "professional_tax": float(item.professional_tax) if item.professional_tax is not None else 0.0,
                    "tds": float(item.tds) if item.tds is not None else 0.0,
                    "other_deductions": float(item.other_deductions) if item.other_deductions is not None else 0.0,
                    "total_deductions": float(item.total_deductions) if item.total_deductions is not None else 0.0,
                    "net_pay": float(item.net_pay) if item.net_pay is not None else 0.0,
                    "pf_employer": float(item.pf_employer) if item.pf_employer is not None else 0.0,
                    "esi_employer": float(item.esi_employer) if item.esi_employer is not None else 0.0,
                    "employer_cost": float(item.employer_cost) if item.employer_cost is not None else 0.0,
                    "calculation_note": item.calculation_note or "",
                })
            return results

    # -------------------------------------------------------------------------
    # LEDGER DATA FETCHING
    # -------------------------------------------------------------------------
    def fetch_ledger_data(
        self,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        account_code: Optional[int] = None,
        source_type: Optional[str] = None,
        status: Optional[str] = None,
        since: Optional[datetime] = None,
    ) -> List[Dict[str, Any]]:
        entries_df = self.ledger_service.journal_entries_dataframe.copy()
        lines_df = self.ledger_service.journal_lines_dataframe.copy()
        coa_df = self.ledger_service.chart_of_accounts_dataframe.copy()

        if entries_df.empty or lines_df.empty:
            return []

        # Merge lines with entries
        merged = lines_df.merge(entries_df, on="entry_id", how="inner", suffixes=("_line", "_entry"))

        # Merge with Chart of Accounts if available
        if not coa_df.empty and "account_code" in coa_df.columns:
            merged = merged.merge(
                coa_df[["account_code", "account_name", "account_type"]],
                on="account_code",
                how="left",
            )
        else:
            merged["account_name"] = ""
            merged["account_type"] = ""

        # Filters
        if status:
            merged = merged[merged["status"].astype(str).str.upper() == status.strip().upper()]

        if source_type:
            merged = merged[merged["source_type"].astype(str).str.upper() == source_type.strip().upper()]

        if account_code is not None:
            merged = merged[merged["account_code"] == account_code]

        if start_date:
            start_str = start_date.isoformat()
            merged = merged[merged["entry_date"].astype(str) >= start_str]

        if end_date:
            end_str = end_date.isoformat()
            merged = merged[merged["entry_date"].astype(str) <= end_str]

        if since:
            since_iso = since.isoformat()
            # check created_at or entry_date
            if "created_at" in merged.columns:
                merged = merged[
                    (merged["created_at"].astype(str) >= since_iso)
                    | (merged["entry_date"].astype(str) >= since_iso[:10])
                ]
            else:
                merged = merged[merged["entry_date"].astype(str) >= since_iso[:10]]

        merged = merged.sort_values(by=["entry_date", "entry_id", "line_no"])

        results = []
        for _, row in merged.iterrows():
            results.append({
                "entry_id": str(row.get("entry_id", "")),
                "entry_date": str(row.get("entry_date", "")),
                "posting_period": str(row.get("posting_period", "")),
                "financial_year": str(row.get("financial_year", "")),
                "source_type": str(row.get("source_type", "")),
                "source_id": str(row.get("source_id", "")),
                "line_id": str(row.get("line_id", "")),
                "line_no": int(row.get("line_no", 1)) if pd_not_null(row.get("line_no")) else 1,
                "account_code": int(row.get("account_code", 0)) if pd_not_null(row.get("account_code")) else 0,
                "account_name": str(row.get("account_name", "")),
                "account_type": str(row.get("account_type", "")),
                "debit": float(row.get("debit", 0.0)) if pd_not_null(row.get("debit")) else 0.0,
                "credit": float(row.get("credit", 0.0)) if pd_not_null(row.get("credit")) else 0.0,
                "cost_center_department_id": str(row.get("cost_center_department_id", "")) if pd_not_null(row.get("cost_center_department_id")) else "",
                "description": str(row.get("description", "")) if pd_not_null(row.get("description")) else "",
                "line_description": str(row.get("line_description", "")) if pd_not_null(row.get("line_description")) else "",
                "status": str(row.get("status", "")),
                "created_by": str(row.get("created_by", "")),
                "created_at": str(row.get("created_at", "")),
            })
        return results

    # -------------------------------------------------------------------------
    # INCREMENTAL SUMMARY / ALL CHANGES
    # -------------------------------------------------------------------------
    def fetch_incremental_summary(self, since: datetime) -> Dict[str, Any]:
        emp_changes = self.fetch_employees_data(since=since)
        payroll_changes = self.fetch_payroll_data(since=since)
        ledger_changes = self.fetch_ledger_data(since=since)

        return {
            "since": since.isoformat(),
            "exported_at": datetime.utcnow().isoformat() + "Z",
            "counts": {
                "employees": len(emp_changes),
                "payroll_items": len(payroll_changes),
                "ledger_lines": len(ledger_changes),
            },
            "data": {
                "employees": emp_changes,
                "payroll_items": payroll_changes,
                "ledger_lines": ledger_changes,
            },
        }

    # -------------------------------------------------------------------------
    # STREAMING CSV GENERATOR
    # -------------------------------------------------------------------------
    @staticmethod
    def stream_csv_chunks(
        data: List[Dict[str, Any]],
        fieldnames: List[str],
        chunk_size: int = 250,
    ) -> Generator[str, None, None]:
        buffer = io.StringIO()
        writer = csv.DictWriter(buffer, fieldnames=fieldnames, lineterminator="\r\n")
        writer.writeheader()
        yield buffer.getvalue()
        buffer.seek(0)
        buffer.truncate(0)

        chunk_counter = 0
        for row in data:
            # sanitize row to only expected fieldnames
            sanitized = {k: row.get(k, "") for k in fieldnames}
            writer.writerow(sanitized)
            chunk_counter += 1
            if chunk_counter >= chunk_size:
                yield buffer.getvalue()
                buffer.seek(0)
                buffer.truncate(0)
                chunk_counter = 0

        if chunk_counter > 0:
            yield buffer.getvalue()

    # -------------------------------------------------------------------------
    # EXCEL GENERATOR (OPENPYXL)
    # -------------------------------------------------------------------------
    @staticmethod
    def build_excel_workbook(
        data: List[Dict[str, Any]],
        fieldnames: List[str],
        sheet_title: str = "Export",
    ) -> io.BytesIO:
        if openpyxl is None:
            raise RuntimeError("openpyxl is required for Excel export. Please install openpyxl.")
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = sheet_title[:30]

        # Header styling
        header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="1B3C1D", end_color="1B3C1D", fill_type="solid")
        thin_border_side = Side(border_style="thin", color="CCCCCC")
        cell_border = Border(left=thin_border_side, right=thin_border_side, top=thin_border_side, bottom=thin_border_side)
        align_left = Alignment(horizontal="left", vertical="center")
        align_right = Alignment(horizontal="right", vertical="center")

        ws.append(fieldnames)
        for col_idx in range(1, len(fieldnames) + 1):
            cell = ws.cell(row=1, column=col_idx)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.border = cell_border
        ws.row_dimensions[1].height = 24

        # Append data rows
        row_idx = 2
        for item in data:
            row_values = []
            for field in fieldnames:
                val = item.get(field, "")
                row_values.append(val)
            ws.append(row_values)

            for col_idx, val in enumerate(row_values, start=1):
                cell = ws.cell(row=row_idx, column=col_idx)
                cell.border = cell_border
                if isinstance(val, (int, float)):
                    cell.alignment = align_right
                    if isinstance(val, float):
                        cell.number_format = "#,##0.00"
                else:
                    cell.alignment = align_left
            row_idx += 1

        # Auto-adjust column widths
        for col in ws.columns:
            max_len = 0
            col_letter = get_column_letter(col[0].column)
            for cell in col:
                val_str = str(cell.value or "")
                if len(val_str) > max_len:
                    max_len = len(val_str)
            ws.column_dimensions[col_letter].width = min(max(max_len + 3, 12), 45)

        stream = io.BytesIO()
        wb.save(stream)
        stream.seek(0)
        return stream

    @staticmethod
    def build_multi_sheet_excel_workbook(
        sheets_dict: Dict[str, Dict[str, Any]],
    ) -> io.BytesIO:
        if openpyxl is None:
            raise RuntimeError("openpyxl is required for Excel export. Please install openpyxl.")
        wb = openpyxl.Workbook()
        # remove default sheet
        default_sheet = wb.active
        wb.remove(default_sheet)

        header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="1B3C1D", end_color="1B3C1D", fill_type="solid")
        thin_border_side = Side(border_style="thin", color="CCCCCC")
        cell_border = Border(left=thin_border_side, right=thin_border_side, top=thin_border_side, bottom=thin_border_side)
        align_left = Alignment(horizontal="left", vertical="center")
        align_right = Alignment(horizontal="right", vertical="center")

        for sheet_title, info in sheets_dict.items():
            ws = wb.create_sheet(title=sheet_title[:30])
            fieldnames = info.get("fieldnames", [])
            data = info.get("data", [])

            ws.append(fieldnames)
            for col_idx in range(1, len(fieldnames) + 1):
                cell = ws.cell(row=1, column=col_idx)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = Alignment(horizontal="center", vertical="center")
                cell.border = cell_border
            ws.row_dimensions[1].height = 24

            row_idx = 2
            for item in data:
                row_values = [item.get(f, "") for f in fieldnames]
                ws.append(row_values)
                for col_idx, val in enumerate(row_values, start=1):
                    cell = ws.cell(row=row_idx, column=col_idx)
                    cell.border = cell_border
                    if isinstance(val, (int, float)):
                        cell.alignment = align_right
                        if isinstance(val, float):
                            cell.number_format = "#,##0.00"
                    else:
                        cell.alignment = align_left
                row_idx += 1

            for col in ws.columns:
                max_len = 0
                col_letter = get_column_letter(col[0].column)
                for cell in col:
                    val_str = str(cell.value or "")
                    if len(val_str) > max_len:
                        max_len = len(val_str)
                ws.column_dimensions[col_letter].width = min(max(max_len + 3, 12), 45)

        stream = io.BytesIO()
        wb.save(stream)
        stream.seek(0)
        return stream


def pd_not_null(val: Any) -> bool:
    if val is None:
        return False
    val_str = str(val).strip().lower()
    return val_str not in ("", "nan", "none", "null")
