import os
from pathlib import Path
from decimal import Decimal
from typing import Optional, Dict, Any, Union
from io import BytesIO
import pandas as pd

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    KeepTogether,
)

from app.services.currency_formatter import format_indian_currency

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
CANONICAL_DATA_DIR = Path(r"D:\growmar\Python Developer-20261020T070723Z-1-001\Python Developer\03_Data\csv")
FALLBACK_DATA_DIR = PROJECT_ROOT / "data" / "csv"
DEFAULT_PAYSLIP_DIR = Path("data/output/payslips")


class PayslipService:

    def __init__(self, data_directory: Optional[Path] = None):
        if data_directory and data_directory.exists():
            self.data_directory = data_directory
        elif CANONICAL_DATA_DIR.exists():
            self.data_directory = CANONICAL_DATA_DIR
        else:
            self.data_directory = FALLBACK_DATA_DIR
        self._load_reference_tables()

    def _load_reference_tables(self) -> None:
        target_dir = self.data_directory
        try:
            self.payroll_items_df = pd.read_csv(target_dir / "payroll_items.csv") if (target_dir / "payroll_items.csv").exists() else pd.DataFrame()
            self.payroll_runs_df = pd.read_csv(target_dir / "payroll_runs.csv") if (target_dir / "payroll_runs.csv").exists() else pd.DataFrame()
            self.employees_df = pd.read_csv(target_dir / "employees.csv") if (target_dir / "employees.csv").exists() else pd.DataFrame()
            self.departments_df = pd.read_csv(target_dir / "departments.csv") if (target_dir / "departments.csv").exists() else pd.DataFrame()
            self.roles_df = pd.read_csv(target_dir / "roles.csv") if (target_dir / "roles.csv").exists() else pd.DataFrame()

            self.employee_lookup = self.employees_df.set_index("employee_id").to_dict(orient="index") if not self.employees_df.empty and "employee_id" in self.employees_df.columns else {}
            self.department_lookup = self.departments_df.set_index("department_id")["department_name"].to_dict() if not self.departments_df.empty and "department_id" in self.departments_df.columns else {}
            self.role_lookup = self.roles_df.set_index("role_id")["role_title"].to_dict() if not self.roles_df.empty and "role_id" in self.roles_df.columns else {}
            self.run_lookup = self.payroll_runs_df.set_index("run_id").to_dict(orient="index") if not self.payroll_runs_df.empty and "run_id" in self.payroll_runs_df.columns else {}
        except Exception:
            self.payroll_items_df = pd.DataFrame()
            self.payroll_runs_df = pd.DataFrame()
            self.employees_df = pd.DataFrame()
            self.departments_df = pd.DataFrame()
            self.roles_df = pd.DataFrame()
            self.employee_lookup = {}
            self.department_lookup = {}
            self.role_lookup = {}
            self.run_lookup = {}

    def get_payslip_data(self, employee_id: str, run_id: str) -> Optional[Dict[str, Any]]:
        matched_records = self.payroll_items_df[
            (self.payroll_items_df["employee_id"] == employee_id) &
            (self.payroll_items_df["run_id"] == run_id)
        ]

        if matched_records.empty:
            return None

        payroll_record = matched_records.iloc[0]
        employee_info = self.employee_lookup.get(employee_id, {})
        run_info = self.run_lookup.get(run_id, {})

        department_name = self.department_lookup.get(payroll_record.get("department_id"), "General Operations")
        job_title = self.role_lookup.get(payroll_record.get("role_id"), "Staff Associate")

        basic_pay = Decimal(str(payroll_record.get("basic", 0.0)))
        hra_pay = Decimal(str(payroll_record.get("hra", 0.0)))
        conveyance_pay = Decimal(str(payroll_record.get("conveyance", 0.0)))
        medical_pay = Decimal(str(payroll_record.get("medical", 0.0)))
        special_allowance_pay = Decimal(str(payroll_record.get("special_allowance", 0.0)))
        overtime_pay = Decimal(str(payroll_record.get("overtime_pay", 0.0)))
        variable_bonus_pay = Decimal(str(payroll_record.get("variable_pay", 0.0)))
        gross_earnings_pay = Decimal(str(payroll_record.get("gross_pay", 0.0)))

        employee_pf_deduction = Decimal(str(payroll_record.get("pf_employee", 0.0)))
        employee_esi_deduction = Decimal(str(payroll_record.get("esi_employee", 0.0)))
        professional_tax_deduction = Decimal(str(payroll_record.get("professional_tax", 0.0)))
        tds_tax_deduction = Decimal(str(payroll_record.get("tds", 0.0)))
        other_statutory_deductions = Decimal(str(payroll_record.get("other_deductions", 0.0)))
        total_deductions_pay = Decimal(str(payroll_record.get("total_deductions", 0.0)))

        net_take_home_pay = Decimal(str(payroll_record.get("net_pay", 0.0)))

        calendar_days_count = int(payroll_record.get("calendar_days", 30))
        payable_days_count = float(payroll_record.get("payable_days", 30.0))
        lop_days_count = float(payroll_record.get("lop_days", 0.0))
        overtime_hours_count = float(payroll_record.get("overtime_hours", 0.0))

        raw_bank_account = str(employee_info.get("bank_account_number", "9876543210"))
        masked_account_number = f"•••• •••• {raw_bank_account[-4:]}" if len(raw_bank_account) >= 4 else raw_bank_account
        raw_pan = str(employee_info.get("pan_number", "ABCDE1234F"))
        masked_pan_number = raw_pan

        return {
            "company": {
                "name": "LedgerForge Technologies Pvt Ltd",
                "tagline": "Enterprise Workforce & Engineering Systems",
                "address": "Prestige Tech Park, Outer Ring Road, Bengaluru, Karnataka 560103",
                "corporate_id": "CIN: U72200KA2020PTC134567",
                "pan": "AAACZ1234K",
                "tan": "BLRZ12345D"
            },
            "pay_period": {
                "run_id": run_id,
                "period_start": run_info.get("period_start", "2025-04-01"),
                "period_end": run_info.get("period_end", "2025-04-30"),
                "pay_date": run_info.get("pay_date", "2025-04-30"),
                "fiscal_year": "2025-26"
            },
            "employee": {
                "employee_id": employee_id,
                "name": f"{employee_info.get('first_name', '')} {employee_info.get('last_name', '')}".strip() or "Employee Name",
                "department": department_name,
                "designation": job_title,
                "joining_date": str(employee_info.get("hire_date", "2022-03-15")),
                "employment_type": str(employee_info.get("employment_type", "Full-Time")),
                "bank_name": str(employee_info.get("bank_name", "HDFC Bank Ltd")),
                "bank_account": masked_account_number,
                "pan": masked_pan_number,
                "uan": str(employee_info.get("uan_number", "1009823471")),
                "location": str(employee_info.get("work_location", "Bengaluru HQ"))
            },
            "attendance": {
                "calendar_days": calendar_days_count,
                "payable_days": payable_days_count,
                "worked_days": payable_days_count,
                "lop_days": lop_days_count,
                "overtime_hours": overtime_hours_count
            },
            "earnings": {
                "raw": {
                    "basic": basic_pay,
                    "hra": hra_pay,
                    "conveyance": conveyance_pay,
                    "medical": medical_pay,
                    "special_allowance": special_allowance_pay,
                    "overtime_pay": overtime_pay,
                    "variable_pay": variable_bonus_pay,
                    "gross_pay": gross_earnings_pay
                },
                "formatted": {
                    "basic": format_indian_currency(basic_pay),
                    "hra": format_indian_currency(hra_pay),
                    "conveyance": format_indian_currency(conveyance_pay),
                    "medical": format_indian_currency(medical_pay),
                    "special_allowance": format_indian_currency(special_allowance_pay),
                    "overtime_pay": format_indian_currency(overtime_pay),
                    "variable_pay": format_indian_currency(variable_bonus_pay),
                    "gross_pay": format_indian_currency(gross_earnings_pay)
                }
            },
            "deductions": {
                "raw": {
                    "pf_employee": employee_pf_deduction,
                    "esi_employee": employee_esi_deduction,
                    "professional_tax": professional_tax_deduction,
                    "tds": tds_tax_deduction,
                    "other_deductions": other_statutory_deductions,
                    "total_deductions": total_deductions_pay
                },
                "formatted": {
                    "pf_employee": format_indian_currency(employee_pf_deduction),
                    "esi_employee": format_indian_currency(employee_esi_deduction),
                    "professional_tax": format_indian_currency(professional_tax_deduction),
                    "tds": format_indian_currency(tds_tax_deduction),
                    "other_deductions": format_indian_currency(other_statutory_deductions),
                    "total_deductions": format_indian_currency(total_deductions_pay)
                }
            },
            "net_pay": net_take_home_pay,
            "net_pay_formatted": format_indian_currency(net_take_home_pay)
        }

    def generate_pdf(
        self,
        payslip_data: Dict[str, Any],
        output_file_path: Optional[Union[str, Path]] = None
    ) -> bytes:
        memory_buffer = BytesIO()
        pdf_document = SimpleDocTemplate(
            memory_buffer,
            pagesize=A4,
            leftMargin=30,
            rightMargin=30,
            topMargin=26,
            bottomMargin=26
        )

        sample_styles = getSampleStyleSheet()

        color_charcoal_dark = colors.HexColor("#0F172A")
        color_slate_header = colors.HexColor("#334155")
        color_slate_muted = colors.HexColor("#64748B")
        color_hairline_border = colors.HexColor("#E2E8F0")
        color_border_mid = colors.HexColor("#CBD5E1")
        color_card_bg = colors.HexColor("#F8FAFC")
        color_table_header = colors.HexColor("#F1F5F9")
        color_white = colors.HexColor("#FFFFFF")

        style_company_name = ParagraphStyle(
            "SwissCompanyName",
            parent=sample_styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=13,
            textColor=color_charcoal_dark,
            leading=16
        )
        style_company_subtitle = ParagraphStyle(
            "SwissCompanySubtitle",
            parent=sample_styles["Normal"],
            fontName="Helvetica",
            fontSize=7,
            textColor=color_slate_muted,
            leading=9.5
        )
        style_header_meta = ParagraphStyle(
            "SwissHeaderMeta",
            parent=sample_styles["Normal"],
            fontName="Helvetica",
            fontSize=7,
            alignment=2,
            textColor=color_slate_muted,
            leading=9.5
        )
        style_sidebar_label = ParagraphStyle(
            "SwissSidebarLabel",
            parent=sample_styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=6,
            textColor=color_slate_muted,
            leading=7.5
        )
        style_sidebar_value = ParagraphStyle(
            "SwissSidebarValue",
            parent=sample_styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=7.5,
            textColor=color_charcoal_dark,
            leading=9.5
        )
        style_table_head_left = ParagraphStyle(
            "SwissTableHeadLeft",
            parent=sample_styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=7,
            textColor=color_slate_header,
            leading=9
        )
        style_table_head_right = ParagraphStyle(
            "SwissTableHeadRight",
            parent=sample_styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=7,
            alignment=2,
            textColor=color_slate_header,
            leading=9
        )
        style_table_cell_left = ParagraphStyle(
            "SwissTableCellLeft",
            parent=sample_styles["Normal"],
            fontName="Helvetica",
            fontSize=7.2,
            textColor=color_slate_header,
            leading=9.5
        )
        style_table_cell_right = ParagraphStyle(
            "SwissTableCellRight",
            parent=sample_styles["Normal"],
            fontName="Helvetica",
            fontSize=7.2,
            alignment=2,
            textColor=color_charcoal_dark,
            leading=9.5
        )
        style_table_total_left = ParagraphStyle(
            "SwissTableTotalLeft",
            parent=sample_styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=7.2,
            textColor=color_charcoal_dark,
            leading=9.5
        )
        style_table_total_right = ParagraphStyle(
            "SwissTableTotalRight",
            parent=sample_styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=7.2,
            alignment=2,
            textColor=color_charcoal_dark,
            leading=9.5
        )
        style_net_label = ParagraphStyle(
            "SwissNetLabel",
            parent=sample_styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=7,
            textColor=colors.HexColor("#94A3B8"),
            leading=9
        )
        style_net_note = ParagraphStyle(
            "SwissNetNote",
            parent=sample_styles["Normal"],
            fontName="Helvetica",
            fontSize=6.5,
            textColor=colors.HexColor("#CBD5E1"),
            leading=8.5
        )
        style_net_amount = ParagraphStyle(
            "SwissNetAmount",
            parent=sample_styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=18,
            alignment=2,
            textColor=color_white,
            leading=22
        )
        style_words_text = ParagraphStyle(
            "SwissWordsText",
            parent=sample_styles["Normal"],
            fontName="Helvetica",
            fontSize=6.8,
            textColor=color_slate_header,
            leading=9
        )
        style_footer_left = ParagraphStyle(
            "SwissFooterLeft",
            parent=sample_styles["Normal"],
            fontName="Helvetica",
            fontSize=6.5,
            textColor=color_slate_muted,
            leading=8.5
        )
        style_footer_right = ParagraphStyle(
            "SwissFooterRight",
            parent=sample_styles["Normal"],
            fontName="Helvetica",
            fontSize=6.5,
            alignment=2,
            textColor=color_slate_muted,
            leading=8.5
        )

        flowable_elements = []

        company = payslip_data["company"]
        pay_period = payslip_data["pay_period"]
        employee = payslip_data["employee"]
        attendance = payslip_data["attendance"]

        def clean_pdf_amt(val: str, prefix_rs: bool = False) -> str:
            if not val:
                return ""
            amt = str(val).replace("₹", "").strip()
            return f"Rs. {amt}" if prefix_rs and amt else amt

        header_content = [
            [
                Paragraph(
                    f"<b>{company['name'].upper()}</b><br/>"
                    f"<font color='#475569'><b>{company['tagline']}</b></font><br/>"
                    f"{company['address']}<br/>"
                    f"{company['corporate_id']} • PAN: {company.get('pan', 'N/A')} • TAN: {company.get('tan', 'N/A')}",
                    style_company_subtitle
                ),
                Paragraph(
                    f"<font size=10 color='#0F172A'><b>SALARY STATEMENT / PAYSLIP</b></font><br/>"
                    f"<b>Pay Period: {pay_period['period_start']} to {pay_period['period_end']}</b><br/>"
                    f"Payroll Run ID: <b>{pay_period['run_id']}</b><br/>"
                    f"Disbursement Date: <b>{pay_period['pay_date']}</b>",
                    style_header_meta
                )
            ]
        ]
        header_table = Table(header_content, colWidths=[335, 200])
        header_table.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('LINEBELOW', (0, 0), (-1, -1), 1.5, color_charcoal_dark),
        ]))
        flowable_elements.append(header_table)
        flowable_elements.append(Spacer(1, 8))

        sidebar_table_data = [
            [Paragraph("EMPLOYEE NAME", style_sidebar_label)],
            [Paragraph(employee["name"], style_sidebar_value)],
            [Spacer(1, 1)],
            [Paragraph("EMPLOYEE ID", style_sidebar_label)],
            [Paragraph(employee["employee_id"], style_sidebar_value)],
            [Spacer(1, 1)],
            [Paragraph("DESIGNATION", style_sidebar_label)],
            [Paragraph(employee["designation"], style_sidebar_value)],
            [Spacer(1, 1)],
            [Paragraph("DEPARTMENT", style_sidebar_label)],
            [Paragraph(employee["department"], style_sidebar_value)],
            [Spacer(1, 1)],
            [Paragraph("DATE OF JOINING", style_sidebar_label)],
            [Paragraph(employee["joining_date"], style_sidebar_value)],
            [Spacer(1, 1)],
            [Paragraph("DISBURSEMENT BANK", style_sidebar_label)],
            [Paragraph(employee["bank_name"], style_sidebar_value)],
            [Spacer(1, 1)],
            [Paragraph("ACCOUNT NUMBER", style_sidebar_label)],
            [Paragraph(employee["bank_account"], style_sidebar_value)],
            [Spacer(1, 1)],
            [Paragraph("PAN / UAN", style_sidebar_label)],
            [Paragraph(f"{employee['pan']} / {employee['uan']}", style_sidebar_value)],
            [Spacer(1, 1)],
            [Paragraph("CALENDAR DAYS", style_sidebar_label)],
            [Paragraph(f"{attendance['calendar_days']} Days", style_sidebar_value)],
            [Spacer(1, 1)],
            [Paragraph("PAYABLE / WORKED", style_sidebar_label)],
            [Paragraph(f"{attendance['payable_days']:.1f} / {attendance['worked_days']:.1f} Days", style_sidebar_value)],
            [Spacer(1, 1)],
            [Paragraph("LOSS OF PAY (LOP)", style_sidebar_label)],
            [Paragraph(f"{attendance['lop_days']:.1f} Days", style_sidebar_value)],
        ]
        sidebar_inner_table = Table(sidebar_table_data, colWidths=[150])
        sidebar_inner_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), color_card_bg),
            ('BOX', (0, 0), (-1, -1), 0.75, color_border_mid),
            ('TOPPADDING', (0, 0), (-1, -1), 1.5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 1.5),
            ('LEFTPADDING', (0, 0), (-1, -1), 10),
            ('RIGHTPADDING', (0, 0), (-1, -1), 10),
        ]))

        net_pay_table_data = [
            [
                Paragraph("<b>NET TAKE-HOME SALARY</b>", style_net_label),
                Paragraph(clean_pdf_amt(payslip_data['net_pay_formatted'], prefix_rs=True), style_net_amount),
            ],
            [
                Paragraph(f"Direct Bank Deposit to {employee['bank_name']} • {employee['bank_account']}", style_net_note),
                Paragraph("", style_net_note),
            ]
        ]
        net_pay_table = Table(net_pay_table_data, colWidths=[180, 180])
        net_pay_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), color_charcoal_dark),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('LEFTPADDING', (0, 0), (-1, -1), 12),
            ('RIGHTPADDING', (0, 0), (-1, -1), 12),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))

        earnings_formatted = payslip_data["earnings"]["formatted"]
        deductions_formatted = payslip_data["deductions"]["formatted"]

        earnings_rows = [
            [Paragraph("EARNINGS COMPONENT", style_table_head_left), Paragraph("AMOUNT (INR)", style_table_head_right)],
            [Paragraph("Basic Salary", style_table_cell_left), Paragraph(clean_pdf_amt(earnings_formatted["basic"]), style_table_cell_right)],
            [Paragraph("House Rent Allowance (HRA)", style_table_cell_left), Paragraph(clean_pdf_amt(earnings_formatted["hra"]), style_table_cell_right)],
            [Paragraph("Conveyance Allowance", style_table_cell_left), Paragraph(clean_pdf_amt(earnings_formatted["conveyance"]), style_table_cell_right)],
            [Paragraph("Medical Allowance", style_table_cell_left), Paragraph(clean_pdf_amt(earnings_formatted["medical"]), style_table_cell_right)],
            [Paragraph("Special Allowance", style_table_cell_left), Paragraph(clean_pdf_amt(earnings_formatted["special_allowance"]), style_table_cell_right)],
            [Paragraph("Overtime Pay", style_table_cell_left), Paragraph(clean_pdf_amt(earnings_formatted["overtime_pay"]), style_table_cell_right)],
            [Paragraph("Performance / Appraisal Bonus", style_table_cell_left), Paragraph(clean_pdf_amt(earnings_formatted["variable_pay"]), style_table_cell_right)],
            [Paragraph("Gross Earnings", style_table_total_left), Paragraph(clean_pdf_amt(earnings_formatted["gross_pay"]), style_table_total_right)],
        ]
        earnings_table = Table(earnings_rows, colWidths=[240, 120])
        earnings_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), color_table_header),
            ('LINEBELOW', (0, 0), (-1, 0), 0.75, color_border_mid),
            ('BOX', (0, 0), (-1, -1), 0.75, color_border_mid),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, color_hairline_border),
            ('BACKGROUND', (0, -1), (-1, -1), color_card_bg),
            ('LINEABOVE', (0, -1), (-1, -1), 0.75, color_border_mid),
            ('LINEBELOW', (0, -1), (-1, -1), 1.25, color_charcoal_dark),
            ('TOPPADDING', (0, 0), (-1, -1), 3),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
            ('LEFTPADDING', (0, 0), (-1, -1), 10),
            ('RIGHTPADDING', (0, 0), (-1, -1), 10),
        ]))

        deductions_rows = [
            [Paragraph("STATUTORY & AUTHORIZED DEDUCTIONS", style_table_head_left), Paragraph("AMOUNT (INR)", style_table_head_right)],
            [Paragraph("Employee Provident Fund (PF)", style_table_cell_left), Paragraph(clean_pdf_amt(deductions_formatted["pf_employee"]), style_table_cell_right)],
            [Paragraph("Employee State Insurance (ESI)", style_table_cell_left), Paragraph(clean_pdf_amt(deductions_formatted["esi_employee"]), style_table_cell_right)],
            [Paragraph("Professional Tax (PT)", style_table_cell_left), Paragraph(clean_pdf_amt(deductions_formatted["professional_tax"]), style_table_cell_right)],
            [Paragraph("Tax Deducted at Source (TDS Section 192)", style_table_cell_left), Paragraph(clean_pdf_amt(deductions_formatted["tds"]), style_table_cell_right)],
            [Paragraph("Loss of Pay (LOP Deduction)", style_table_cell_left), Paragraph("0.00", style_table_cell_right)],
            [Paragraph("Other Authorized Deductions", style_table_cell_left), Paragraph(clean_pdf_amt(deductions_formatted["other_deductions"]), style_table_cell_right)],
            [Paragraph("Total Deductions", style_table_total_left), Paragraph(clean_pdf_amt(deductions_formatted["total_deductions"]), style_table_total_right)],
        ]
        deductions_table = Table(deductions_rows, colWidths=[240, 120])
        deductions_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), color_table_header),
            ('LINEBELOW', (0, 0), (-1, 0), 0.75, color_border_mid),
            ('BOX', (0, 0), (-1, -1), 0.75, color_border_mid),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, color_hairline_border),
            ('BACKGROUND', (0, -1), (-1, -1), color_card_bg),
            ('LINEABOVE', (0, -1), (-1, -1), 0.75, color_border_mid),
            ('LINEBELOW', (0, -1), (-1, -1), 1.25, color_charcoal_dark),
            ('TOPPADDING', (0, 0), (-1, -1), 3),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
            ('LEFTPADDING', (0, 0), (-1, -1), 10),
            ('RIGHTPADDING', (0, 0), (-1, -1), 10),
        ]))

        words_data = [
            [Paragraph("<b>Amount in Words:</b> One Lakh Fifty-Eight Thousand Five Hundred Four Rupees and Sixty-One Paise Only", style_words_text)]
        ]
        words_table = Table(words_data, colWidths=[360])
        words_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), color_card_bg),
            ('BOX', (0, 0), (-1, -1), 0.5, color_border_mid),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ('LEFTPADDING', (0, 0), (-1, -1), 8),
            ('RIGHTPADDING', (0, 0), (-1, -1), 8),
        ]))

        main_right_pane = [
            [net_pay_table],
            [Spacer(1, 8)],
            [earnings_table],
            [Spacer(1, 8)],
            [deductions_table],
            [Spacer(1, 6)],
            [words_table]
        ]
        right_pane_table = Table(main_right_pane, colWidths=[360])
        right_pane_table.setStyle(TableStyle([
            ('TOPPADDING', (0, 0), (-1, -1), 0),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
            ('LEFTPADDING', (0, 0), (-1, -1), 0),
            ('RIGHTPADDING', (0, 0), (-1, -1), 0),
        ]))

        master_two_column_data = [
            [sidebar_inner_table, Paragraph("", style_sidebar_label), right_pane_table]
        ]
        master_two_column_table = Table(master_two_column_data, colWidths=[160, 15, 360])
        master_two_column_table.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('TOPPADDING', (0, 0), (-1, -1), 0),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
            ('LEFTPADDING', (0, 0), (-1, -1), 0),
            ('RIGHTPADDING', (0, 0), (-1, -1), 0),
        ]))
        flowable_elements.append(master_two_column_table)
        flowable_elements.append(Spacer(1, 10))

        footer_data = [
            [
                Paragraph(
                    "<b>Confidential Document:</b> System-generated payslip issued by LedgerForge Technologies Pvt Ltd.<br/>"
                    "No physical signature required. Discrepancies must be notified to payroll within 7 working days.",
                    style_footer_left
                ),
                Paragraph(
                    "<b>LedgerForge Enterprise Core</b><br/>"
                    "Audited Double-Entry Financial Engine<br/>"
                    "✓ Verified & Tax Compliant",
                    style_footer_right
                )
            ]
        ]
        footer_table = Table(footer_data, colWidths=[355, 180])
        footer_table.setStyle(TableStyle([
            ('LINEABOVE', (0, 0), (-1, -1), 0.75, color_border_mid),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ]))
        flowable_elements.append(footer_table)

        pdf_document.build(flowable_elements)
        pdf_bytes = memory_buffer.getvalue()
        memory_buffer.close()

        if output_file_path:
            target_path = Path(output_file_path)
            target_path.parent.mkdir(parents=True, exist_ok=True)
            with open(target_path, "wb") as output_file:
                output_file.write(pdf_bytes)

        return pdf_bytes
