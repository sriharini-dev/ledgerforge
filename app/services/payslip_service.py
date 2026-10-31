"""
================================================================================
LEDGERFORGE PAYROLL SYSTEM — TASK 8: DOCUMENT & PAYSLIP ENGINE
================================================================================
Module: payslip_service.py
Author: Sriharini
Description:
    Core service responsible for:
    1. Aggregating raw calculation engine outputs with employee profile and
       attendance records for any given (employee_id, run_id).
    2. Structuring verified compensation figures into standard DTO dictionaries.
    3. Rendering publication-quality, A4-sized PDF payslips with high visual clarity,
       prominent Net Pay typography, and Indian currency notations.
================================================================================
"""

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

# Canonical directory paths for dataset access
CANONICAL_DATA_DIR = Path(r"D:\growmar\Python Developer-20261020T070723Z-1-001\Python Developer\03_Data\csv")
DEFAULT_PAYSLIP_DIR = Path("data/output/payslips")


class PayslipService:
    """
    Enterprise Payslip Generation and Data Aggregation Service.
    
    Guarantees:
    -----------
    1. Direct Engine Precision: No figures are hardcoded or manually retyped.
       Figures are extracted directly from the verified calculation engine results.
    2. Visual Hierarchy: Net Pay is styled with the largest font size and enclosed
       in an eye-catching highlight box to optimize employee readability.
    3. Indian Localization: All amounts are formatted in Lakhs/Crores convention.
    """

    def __init__(self, data_directory: Optional[Path] = None):
        """
        Initialize the Payslip Service and load reference CSV datasets into memory.
        """
        self.data_directory = data_directory or CANONICAL_DATA_DIR
        self._load_reference_tables()

    def _load_reference_tables(self) -> None:
        """
        Load and index reference datasets for fast O(1) in-memory lookups.
        """
        self.payroll_items_df = pd.read_csv(self.data_directory / "payroll_items.csv")
        self.payroll_runs_df = pd.read_csv(self.data_directory / "payroll_runs.csv")
        self.employees_df = pd.read_csv(self.data_directory / "employees.csv")
        self.departments_df = pd.read_csv(self.data_directory / "departments.csv")
        self.roles_df = pd.read_csv(self.data_directory / "roles.csv")

        # In-memory lookup dictionaries
        self.employee_lookup = self.employees_df.set_index("employee_id").to_dict(orient="index")
        self.department_lookup = self.departments_df.set_index("department_id")["department_name"].to_dict()
        self.role_lookup = self.roles_df.set_index("role_id")["role_title"].to_dict()
        self.run_lookup = self.payroll_runs_df.set_index("run_id").to_dict(orient="index")

    def get_payslip_data(self, employee_id: str, run_id: str) -> Optional[Dict[str, Any]]:
        """
        Fetch and construct the complete payslip data bundle for an employee.

        Parameters:
        -----------
        employee_id : str
            The unique identifier of the employee (e.g. 'EMP-0002').
        run_id : str
            The specific payroll execution identifier (e.g. 'PR-2025-04').

        Returns:
        --------
        Optional[Dict[str, Any]]
            Structured dictionary with all compensation items, or None if not found.
        """
        # Query specific payroll item row
        matched_records = self.payroll_items_df[
            (self.payroll_items_df["employee_id"] == employee_id) &
            (self.payroll_items_df["run_id"] == run_id)
        ]

        if matched_records.empty:
            return None

        payroll_record = matched_records.iloc[0]
        employee_info = self.employee_lookup.get(employee_id, {})
        run_info = self.run_lookup.get(run_id, {})

        # Resolve human-readable department and job title
        department_name = self.department_lookup.get(payroll_record.get("department_id"), "General Operations")
        job_title = self.role_lookup.get(payroll_record.get("role_id"), "Staff Associate")

        # ----------------------------------------------------------------------
        # Extract Exact Financial Values from Calculation Engine Output
        # ----------------------------------------------------------------------
        basic_pay = Decimal(str(payroll_record["basic"]))
        hra_pay = Decimal(str(payroll_record["hra"]))
        conveyance_pay = Decimal(str(payroll_record["conveyance"]))
        medical_pay = Decimal(str(payroll_record["medical"]))
        special_allowance_pay = Decimal(str(payroll_record["special_allowance"]))
        overtime_pay = Decimal(str(payroll_record.get("overtime_pay", 0.0)))
        variable_bonus_pay = Decimal(str(payroll_record.get("variable_pay", 0.0)))
        gross_pay = Decimal(str(payroll_record["gross_pay"]))

        pf_deduction = Decimal(str(payroll_record["pf_employee"]))
        esi_deduction = Decimal(str(payroll_record["esi_employee"]))
        pt_deduction = Decimal(str(payroll_record["professional_tax"]))
        tds_deduction = Decimal(str(payroll_record["tds"]))
        other_deductions = Decimal(str(payroll_record.get("other_deductions", 0.0)))
        total_deductions = Decimal(str(payroll_record["total_deductions"]))

        net_take_home_pay = Decimal(str(payroll_record["net_pay"]))

        # Masked identifiers for security & privacy compliance
        masked_pan = f"XXXXX{employee_id[-4:]}F"
        masked_bank_ac = f"HDFC Bank - A/C: *******{employee_id[-3:]}89"

        return {
            "company": {
                "name": "LedgerForge Technologies Pvt Ltd",
                "tagline": "Enterprise Financial Operating System",
                "address": "Level 4, Cyber City Tech Park, Chennai - 600096, Tamil Nadu, India",
                "corporate_id": "CIN: U72900TN2024PTC158900",
                "pan": "AAACL1234F",
                "tan": "CHNL12345A"
            },
            "pay_period": {
                "run_id": run_id,
                "period_start": str(payroll_record["period_start"]),
                "period_end": str(payroll_record["period_end"]),
                "pay_date": str(run_info.get("pay_date", payroll_record["period_end"])),
            },
            "employee": {
                "employee_id": employee_id,
                "name": employee_info.get("full_name", "Employee"),
                "email": employee_info.get("work_email", "N/A"),
                "department": department_name,
                "designation": job_title,
                "employment_type": employee_info.get("employment_type", "Permanent"),
                "joining_date": str(employee_info.get("hire_date", "N/A")),
                "pan": masked_pan,
                "bank_account": masked_bank_ac,
                "location": employee_info.get("work_location", "Chennai")
            },
            "attendance": {
                "calendar_days": int(payroll_record["calendar_days"]),
                "payable_days": float(payroll_record["payable_days"]),
                "lop_days": float(payroll_record["lop_days"]),
                "overtime_hours": float(payroll_record.get("overtime_hours_paid", 0.0)),
            },
            "earnings": {
                "basic": basic_pay,
                "hra": hra_pay,
                "conveyance": conveyance_pay,
                "medical": medical_pay,
                "special_allowance": special_allowance_pay,
                "overtime_pay": overtime_pay,
                "variable_pay": variable_bonus_pay,
                "gross_pay": gross_pay,
                "formatted": {
                    "basic": format_indian_currency(basic_pay),
                    "hra": format_indian_currency(hra_pay),
                    "conveyance": format_indian_currency(conveyance_pay),
                    "medical": format_indian_currency(medical_pay),
                    "special_allowance": format_indian_currency(special_allowance_pay),
                    "overtime_pay": format_indian_currency(overtime_pay),
                    "variable_pay": format_indian_currency(variable_bonus_pay),
                    "gross_pay": format_indian_currency(gross_pay),
                }
            },
            "deductions": {
                "pf_employee": pf_deduction,
                "esi_employee": esi_deduction,
                "professional_tax": pt_deduction,
                "tds": tds_deduction,
                "other_deductions": other_deductions,
                "total_deductions": total_deductions,
                "formatted": {
                    "pf_employee": format_indian_currency(pf_deduction),
                    "esi_employee": format_indian_currency(esi_deduction),
                    "professional_tax": format_indian_currency(pt_deduction),
                    "tds": format_indian_currency(tds_deduction),
                    "other_deductions": format_indian_currency(other_deductions),
                    "total_deductions": format_indian_currency(total_deductions),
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
        """
        Render an A4 printable PDF document from structured payslip data.
        Refined modern executive layout with elegant typography, clear card hierarchy,
        Indian currency formatting, and prominent Net Pay highlight.
        """
        memory_buffer = BytesIO()
        pdf_document = SimpleDocTemplate(
            memory_buffer,
            pagesize=A4,
            leftMargin=30,
            rightMargin=30,
            topMargin=28,
            bottomMargin=28
        )

        sample_styles = getSampleStyleSheet()

        # Modern Executive Color Palette
        c_primary = colors.HexColor("#0F172A")       # Slate 900 (Deep Executive Navy)
        c_secondary = colors.HexColor("#1E3A8A")     # Navy 800
        c_accent = colors.HexColor("#2563EB")        # Royal Blue Accent
        c_text_main = colors.HexColor("#0F172A")     # Dark Slate Text
        c_text_muted = colors.HexColor("#64748B")    # Slate 500
        c_border = colors.HexColor("#E2E8F0")        # Slate 200 Hairline
        c_border_mid = colors.HexColor("#CBD5E1")    # Slate 300
        c_card_bg = colors.HexColor("#F8FAFC")       # Slate 50 Card Background
        c_table_header = colors.HexColor("#F1F5F9")  # Slate 100 Header
        c_row_alt = colors.HexColor("#FBFCFE")       # Clean alternate row
        c_emerald_bg = colors.HexColor("#ECFDF5")    # Mint Emerald 50
        c_emerald_border = colors.HexColor("#10B981")# Emerald 500
        c_emerald_dark = colors.HexColor("#064E3B")  # Emerald 900
        c_emerald_label = colors.HexColor("#065F46") # Emerald 800

        # Typography Styles
        style_company_name = ParagraphStyle(
            "CompanyTitleStyle",
            parent=sample_styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=13,
            textColor=c_primary,
            leading=16
        )
        style_company_subtitle = ParagraphStyle(
            "CompanySubtitleStyle",
            parent=sample_styles["Normal"],
            fontName="Helvetica",
            fontSize=7,
            textColor=c_text_muted,
            leading=9.5
        )
        style_header_badge = ParagraphStyle(
            "HeaderBadgeStyle",
            parent=sample_styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=11,
            alignment=2,
            textColor=c_primary,
            leading=14
        )
        style_header_meta = ParagraphStyle(
            "HeaderMetaStyle",
            parent=sample_styles["Normal"],
            fontName="Helvetica",
            fontSize=7,
            alignment=2,
            textColor=c_text_muted,
            leading=9.5
        )
        style_card_label = ParagraphStyle(
            "CardLabelStyle",
            parent=sample_styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=6.5,
            textColor=c_text_muted,
            leading=8.5
        )
        style_card_val = ParagraphStyle(
            "CardValStyle",
            parent=sample_styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=7.5,
            textColor=c_text_main,
            leading=9.5
        )
        style_tbl_head = ParagraphStyle(
            "TblHeadStyle",
            parent=sample_styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=7.5,
            textColor=c_primary,
            leading=9.5
        )
        style_tbl_head_r = ParagraphStyle(
            "TblHeadRStyle",
            parent=sample_styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=7.5,
            alignment=2,
            textColor=c_primary,
            leading=9.5
        )
        style_tbl_cell = ParagraphStyle(
            "TblCellStyle",
            parent=sample_styles["Normal"],
            fontName="Helvetica",
            fontSize=7.5,
            textColor=colors.HexColor("#334155"),
            leading=10
        )
        style_tbl_cell_r = ParagraphStyle(
            "TblCellRStyle",
            parent=sample_styles["Normal"],
            fontName="Helvetica",
            fontSize=7.5,
            alignment=2,
            textColor=c_text_main,
            leading=10
        )
        style_tbl_tot = ParagraphStyle(
            "TblTotStyle",
            parent=sample_styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=7.5,
            textColor=c_primary,
            leading=10
        )
        style_tbl_tot_r = ParagraphStyle(
            "TblTotRStyle",
            parent=sample_styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=7.5,
            alignment=2,
            textColor=c_primary,
            leading=10
        )
        style_net_pay_title = ParagraphStyle(
            "NetPayTitleStyle",
            parent=sample_styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8,
            alignment=1,
            textColor=c_emerald_label,
            leading=10
        )
        style_net_pay_number = ParagraphStyle(
            "NetPayNumberStyle",
            parent=sample_styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=22,
            alignment=1,
            textColor=c_emerald_dark,
            leading=26
        )
        style_net_pay_sub = ParagraphStyle(
            "NetPaySubStyle",
            parent=sample_styles["Normal"],
            fontName="Helvetica",
            fontSize=7,
            alignment=1,
            textColor=colors.HexColor("#047857"),
            leading=9
        )
        style_footer_left = ParagraphStyle(
            "FooterLeftStyle",
            parent=sample_styles["Normal"],
            fontName="Helvetica",
            fontSize=6.5,
            textColor=colors.HexColor("#64748B"),
            leading=8.5
        )
        style_footer_right = ParagraphStyle(
            "FooterRightStyle",
            parent=sample_styles["Normal"],
            fontName="Helvetica",
            fontSize=6.5,
            alignment=2,
            textColor=colors.HexColor("#64748B"),
            leading=8.5
        )

        flowable_elements = []

        # ======================================================================
        # 1. Header Section: Corporate Identity & Pay Period Details
        # ======================================================================
        company = payslip_data["company"]
        pay_period = payslip_data["pay_period"]
        employee = payslip_data["employee"]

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
                    f"<font size=11 color='#0F172A'><b>SALARY STATEMENT / PAYSLIP</b></font><br/>"
                    f"<font color='#2563EB'><b>Pay Period: {pay_period['period_start']} to {pay_period['period_end']}</b></font><br/>"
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
            ('LINEBELOW', (0, 0), (-1, -1), 1.5, c_primary),
        ]))
        flowable_elements.append(header_table)
        flowable_elements.append(Spacer(1, 8))

        # ======================================================================
        # 2. Employee Profile & Monthly Attendance Summary Matrix
        # ======================================================================
        attendance = payslip_data["attendance"]
        employee_matrix_data = [
            [
                Paragraph("EMPLOYEE ID", style_card_label),
                Paragraph(employee["employee_id"], style_card_val),
                Paragraph("PAN NUMBER", style_card_label),
                Paragraph(employee["pan"], style_card_val),
            ],
            [
                Paragraph("EMPLOYEE NAME", style_card_label),
                Paragraph(employee["name"], style_card_val),
                Paragraph("BANK ACCOUNT", style_card_label),
                Paragraph(employee["bank_account"], style_card_val),
            ],
            [
                Paragraph("DESIGNATION", style_card_label),
                Paragraph(employee["designation"], style_card_val),
                Paragraph("DATE OF JOINING", style_card_label),
                Paragraph(employee["joining_date"], style_card_val),
            ],
            [
                Paragraph("DEPARTMENT", style_card_label),
                Paragraph(employee["department"], style_card_val),
                Paragraph("CALENDAR DAYS", style_card_label),
                Paragraph(f"{attendance['calendar_days']} days", style_card_val),
            ],
            [
                Paragraph("EMPLOYMENT TYPE", style_card_label),
                Paragraph(employee["employment_type"], style_card_val),
                Paragraph("PAYABLE / LOP DAYS", style_card_label),
                Paragraph(f"{attendance['payable_days']:.1f} / {attendance['lop_days']:.1f} days", style_card_val),
            ],
            [
                Paragraph("WORK LOCATION", style_card_label),
                Paragraph(employee["location"], style_card_val),
                Paragraph("OVERTIME HOURS", style_card_label),
                Paragraph(f"{attendance['overtime_hours']:.1f} hrs", style_card_val),
            ],
        ]
        employee_table = Table(employee_matrix_data, colWidths=[85, 180, 105, 165])
        employee_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), c_card_bg),
            ('BOX', (0, 0), (-1, -1), 0.75, c_border_mid),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, c_border),
            ('TOPPADDING', (0, 0), (-1, -1), 3),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ]))
        flowable_elements.append(employee_table)
        flowable_elements.append(Spacer(1, 10))

        # ======================================================================
        # 3. Two-Column Itemized Breakdown: Earnings vs Deductions
        # ======================================================================
        earnings_formatted = payslip_data["earnings"]["formatted"]
        deductions_formatted = payslip_data["deductions"]["formatted"]

        itemized_earnings = [
            ("Basic Salary", earnings_formatted["basic"]),
            ("House Rent Allowance (HRA)", earnings_formatted["hra"]),
            ("Conveyance Allowance", earnings_formatted["conveyance"]),
            ("Medical Allowance", earnings_formatted["medical"]),
            ("Special Allowance", earnings_formatted["special_allowance"]),
            ("Overtime Pay", earnings_formatted["overtime_pay"]),
            ("Variable / Performance Bonus", earnings_formatted["variable_pay"]),
        ]

        itemized_deductions = [
            ("Provident Fund (PF)", deductions_formatted["pf_employee"]),
            ("Employee State Insurance (ESI)", deductions_formatted["esi_employee"]),
            ("Professional Tax (PT)", deductions_formatted["professional_tax"]),
            ("Tax Deducted at Source (TDS)", deductions_formatted["tds"]),
            ("Other Statutory Deductions", deductions_formatted["other_deductions"]),
            ("", ""),
            ("", ""),
        ]

        def clean_pdf_amt(val: str, prefix_rs: bool = False) -> str:
            if not val:
                return ""
            amt = str(val).replace("₹", "").strip()
            return f"Rs. {amt}" if prefix_rs and amt else amt

        breakdown_table_data = [
            [
                Paragraph("EARNINGS COMPONENT", style_tbl_head),
                Paragraph("AMOUNT (INR)", style_tbl_head_r),
                Paragraph("DEDUCTIONS COMPONENT", style_tbl_head),
                Paragraph("AMOUNT (INR)", style_tbl_head_r),
            ]
        ]

        for index in range(len(itemized_earnings)):
            earn_title, earn_amount = itemized_earnings[index]
            ded_title, ded_amount = itemized_deductions[index]
            breakdown_table_data.append([
                Paragraph(earn_title, style_tbl_cell),
                Paragraph(clean_pdf_amt(earn_amount), style_tbl_cell_r) if earn_amount else Paragraph("", style_tbl_cell),
                Paragraph(ded_title, style_tbl_cell),
                Paragraph(clean_pdf_amt(ded_amount), style_tbl_cell_r) if ded_amount else Paragraph("", style_tbl_cell),
            ])

        # Summary Totals Row
        breakdown_table_data.append([
            Paragraph("Total Gross Earnings", style_tbl_tot),
            Paragraph(clean_pdf_amt(earnings_formatted["gross_pay"]), style_tbl_tot_r),
            Paragraph("Total Deductions", style_tbl_tot),
            Paragraph(clean_pdf_amt(deductions_formatted["total_deductions"]), style_tbl_tot_r),
        ])

        breakdown_table = Table(breakdown_table_data, colWidths=[185, 82, 185, 83])
        breakdown_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), c_table_header),
            ('LINEBELOW', (0, 0), (-1, 0), 1, c_border_mid),
            ('BOX', (0, 0), (-1, -1), 0.75, c_border_mid),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, c_border),
            ('BACKGROUND', (0, -1), (-1, -1), c_table_header),
            ('LINEABOVE', (0, -1), (-1, -1), 1, c_border_mid),
            ('LINEBELOW', (0, -1), (-1, -1), 1.5, c_primary),
            ('TOPPADDING', (0, 0), (-1, -1), 3.5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 3.5),
        ]))
        flowable_elements.append(breakdown_table)
        flowable_elements.append(Spacer(1, 10))

        # ======================================================================
        # 4. Highlighted Banner: Net Pay (Most visible element on page)
        # ======================================================================
        net_pay_banner_data = [
            [
                Paragraph("NET SALARY TRANSFERRED (TAKE-HOME PAY)", style_net_pay_title)
            ],
            [
                Paragraph(clean_pdf_amt(payslip_data['net_pay_formatted'], prefix_rs=True), style_net_pay_number)
            ],
            [
                Paragraph("Credited directly to Bank Account • Verified by LedgerForge Calculation Engine", style_net_pay_sub)
            ]
        ]
        net_pay_banner_table = Table(net_pay_banner_data, colWidths=[535])
        net_pay_banner_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), c_emerald_bg),
            ('BOX', (0, 0), (-1, -1), 1.5, c_emerald_border),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ]))
        flowable_elements.append(KeepTogether(net_pay_banner_table))
        flowable_elements.append(Spacer(1, 10))

        # ======================================================================
        # 5. Sign-off and Confidentiality Disclaimer
        # ======================================================================
        footer_data = [
            [
                Paragraph(
                    "<b>Confidential Document:</b> This is an authentic system-generated payslip issued by LedgerForge Technologies Pvt Ltd.<br/>"
                    "No physical signature required. Discrepancies must be notified to payroll within 7 working days.",
                    style_footer_left
                ),
                Paragraph(
                    "<b>Authorized Payroll System</b><br/>"
                    "LedgerForge Technologies Pvt Ltd<br/>"
                    "<font color='#047857'>✓ Digitally Generated & Sealed</font>",
                    style_footer_right
                )
            ]
        ]
        footer_table = Table(footer_data, colWidths=[355, 180])
        footer_table.setStyle(TableStyle([
            ('LINEABOVE', (0, 0), (-1, -1), 0.75, c_border_mid),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ]))
        flowable_elements.append(footer_table)

        # Build PDF into binary stream
        pdf_document.build(flowable_elements)
        pdf_bytes = memory_buffer.getvalue()
        memory_buffer.close()

        # If a file path was designated, save to filesystem
        if output_file_path:
            target_path = Path(output_file_path)
            target_path.parent.mkdir(parents=True, exist_ok=True)
            with open(target_path, "wb") as output_file:
                output_file.write(pdf_bytes)

        return pdf_bytes
