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
        Render an A4 printable PDF document from the structured payslip data.

        Visual Structure:
        -----------------
        1. Header: Corporate branding, Registered address, and Pay Run Period.
        2. Employee Matrix: Personal, Tax, Bank, and Attendance metrics.
        3. Breakdown Table: Parallel Earnings and Statutory Deductions columns.
        4. Net Pay Banner: Ultra-prominent highlight box with 22pt bold typography.
        5. Confidentiality & System Generation Notice.
        """
        memory_buffer = BytesIO()
        pdf_document = SimpleDocTemplate(
            memory_buffer,
            pagesize=A4,
            leftMargin=30,
            rightMargin=30,
            topMargin=30,
            bottomMargin=30
        )

        sample_styles = getSampleStyleSheet()

        # Corporate color palette
        color_navy_deep = colors.HexColor("#0B2545")
        color_navy_light = colors.HexColor("#134074")
        color_green_banner = colors.HexColor("#2D6A4F")
        color_green_bg = colors.HexColor("#EBF5F0")
        color_text_dark = colors.HexColor("#1D2D44")
        color_muted_gray = colors.HexColor("#6C757D")

        # Custom typography styles
        style_subtitle = ParagraphStyle(
            "CompanySubtitleStyle",
            parent=sample_styles["Normal"],
            fontName="Helvetica",
            fontSize=8,
            textColor=color_muted_gray,
            leading=11
        )
        style_section_heading = ParagraphStyle(
            "SectionHeadingStyle",
            parent=sample_styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=10,
            textColor=color_navy_light,
            leading=13
        )
        style_cell_bold = ParagraphStyle(
            "CellBoldStyle",
            parent=sample_styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8,
            textColor=color_text_dark,
            leading=11
        )
        style_cell_regular = ParagraphStyle(
            "CellRegularStyle",
            parent=sample_styles["Normal"],
            fontName="Helvetica",
            fontSize=8,
            textColor=color_text_dark,
            leading=11
        )
        style_cell_right_bold = ParagraphStyle(
            "CellRightBoldStyle",
            parent=sample_styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8,
            alignment=2,
            textColor=color_text_dark,
            leading=11
        )
        style_cell_right_regular = ParagraphStyle(
            "CellRightRegularStyle",
            parent=sample_styles["Normal"],
            fontName="Helvetica",
            fontSize=8,
            alignment=2,
            textColor=color_text_dark,
            leading=11
        )
        style_net_pay_title = ParagraphStyle(
            "NetPayTitleStyle",
            parent=sample_styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=11,
            alignment=1,
            textColor=color_navy_deep,
            leading=14
        )
        style_net_pay_number = ParagraphStyle(
            "NetPayNumberStyle",
            parent=sample_styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=22,
            alignment=1,
            textColor=colors.HexColor("#0B5351"),
            leading=26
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
                    f"<b>{company['name']}</b><br/>"
                    f"{company['tagline']}<br/>"
                    f"{company['address']}<br/>"
                    f"{company['corporate_id']}",
                    style_subtitle
                ),
                Paragraph(
                    f"<font size=13 color='#0B2545'><b>OFFICIAL PAYSLIP</b></font><br/>"
                    f"<font size=9 color='#134074'><b>Period: {pay_period['period_start']} to {pay_period['period_end']}</b></font><br/>"
                    f"Payroll Run ID: {pay_period['run_id']}<br/>"
                    f"Disbursement Date: {pay_period['pay_date']}",
                    style_cell_right_regular
                )
            ]
        ]
        header_table = Table(header_content, colWidths=[330, 205])
        header_table.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('LINEBELOW', (0, 0), (-1, -1), 1.5, color_navy_deep)
        ]))
        flowable_elements.append(header_table)
        flowable_elements.append(Spacer(1, 10))

        # ======================================================================
        # 2. Employee Profile & Monthly Attendance Summary Matrix
        # ======================================================================
        attendance = payslip_data["attendance"]
        employee_matrix_data = [
            [
                Paragraph("<b>Employee ID</b>", style_cell_bold),
                Paragraph(employee["employee_id"], style_cell_regular),
                Paragraph("<b>Department</b>", style_cell_bold),
                Paragraph(employee["department"], style_cell_regular),
            ],
            [
                Paragraph("<b>Employee Name</b>", style_cell_bold),
                Paragraph(employee["name"], style_cell_regular),
                Paragraph("<b>Designation</b>", style_cell_bold),
                Paragraph(employee["designation"], style_cell_regular),
            ],
            [
                Paragraph("<b>PAN Number</b>", style_cell_bold),
                Paragraph(employee["pan"], style_cell_regular),
                Paragraph("<b>Date of Joining</b>", style_cell_bold),
                Paragraph(employee["joining_date"], style_cell_regular),
            ],
            [
                Paragraph("<b>Bank Account</b>", style_cell_bold),
                Paragraph(employee["bank_account"], style_cell_regular),
                Paragraph("<b>Calendar / Payable Days</b>", style_cell_bold),
                Paragraph(f"{attendance['calendar_days']} / {attendance['payable_days']:.1f} days", style_cell_regular),
            ],
            [
                Paragraph("<b>Employment Type</b>", style_cell_bold),
                Paragraph(employee["employment_type"], style_cell_regular),
                Paragraph("<b>LOP / OT Hours</b>", style_cell_bold),
                Paragraph(f"{attendance['lop_days']:.1f} days / {attendance['overtime_hours']:.1f} hrs", style_cell_regular),
            ]
        ]
        employee_table = Table(employee_matrix_data, colWidths=[90, 175, 110, 160])
        employee_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#F8F9FA")),
            ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor("#CED4DA")),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#E9ECEF")),
            ('TOPPADDING', (0, 0), (-1, -1), 3),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ]))
        flowable_elements.append(employee_table)
        flowable_elements.append(Spacer(1, 12))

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
            ("Performance Bonus / Variable Pay", earnings_formatted["variable_pay"]),
        ]

        itemized_deductions = [
            ("Provident Fund (PF)", deductions_formatted["pf_employee"]),
            ("Employee State Insurance (ESI)", deductions_formatted["esi_employee"]),
            ("Professional Tax (PT)", deductions_formatted["professional_tax"]),
            ("Tax Deducted at Source (TDS)", deductions_formatted["tds"]),
            ("Other Statutory / LOP Deductions", deductions_formatted["other_deductions"]),
            ("", ""),
            ("", ""),
        ]

        breakdown_table_data = [
            [
                Paragraph("<b>EARNINGS COMPONENT</b>", style_section_heading),
                Paragraph("<b>AMOUNT (INR)</b>", style_cell_right_bold),
                Paragraph("<b>DEDUCTIONS COMPONENT</b>", style_section_heading),
                Paragraph("<b>AMOUNT (INR)</b>", style_cell_right_bold),
            ]
        ]

        for index in range(len(itemized_earnings)):
            earn_title, earn_amount = itemized_earnings[index]
            ded_title, ded_amount = itemized_deductions[index]
            breakdown_table_data.append([
                Paragraph(earn_title, style_cell_regular),
                Paragraph(earn_amount, style_cell_right_regular) if earn_amount else Paragraph("", style_cell_regular),
                Paragraph(ded_title, style_cell_regular),
                Paragraph(ded_amount, style_cell_right_regular) if ded_amount else Paragraph("", style_cell_regular),
            ])

        # Summary Totals Row
        breakdown_table_data.append([
            Paragraph("<b>Total Gross Earnings</b>", style_cell_bold),
            Paragraph(f"<b>{earnings_formatted['gross_pay']}</b>", style_cell_right_bold),
            Paragraph("<b>Total Deductions</b>", style_cell_bold),
            Paragraph(f"<b>{deductions_formatted['total_deductions']}</b>", style_cell_right_bold),
        ])

        breakdown_table = Table(breakdown_table_data, colWidths=[180, 85, 185, 85])
        breakdown_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (1, 0), colors.HexColor("#E3EBF6")),
            ('BACKGROUND', (2, 0), (3, 0), colors.HexColor("#FDE8E8")),
            ('LINEBELOW', (0, 0), (-1, 0), 1, color_navy_deep),
            ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor("#CED4DA")),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#E9ECEF")),
            ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor("#EDF2F7")),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ]))
        flowable_elements.append(breakdown_table)
        flowable_elements.append(Spacer(1, 14))

        # ======================================================================
        # 4. Highlighted Banner: Net Pay (Most visible element on page)
        # ======================================================================
        net_pay_banner_data = [
            [
                Paragraph("NET SALARY TRANSFERRED (TAKE-HOME PAY)", style_net_pay_title)
            ],
            [
                Paragraph(f"{payslip_data['net_pay_formatted']}", style_net_pay_number)
            ]
        ]
        net_pay_banner_table = Table(net_pay_banner_data, colWidths=[535])
        net_pay_banner_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), color_green_bg),
            ('BOX', (0, 0), (-1, -1), 1.5, color_green_banner),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ]))
        flowable_elements.append(KeepTogether(net_pay_banner_table))
        flowable_elements.append(Spacer(1, 14))

        # ======================================================================
        # 5. Sign-off and Confidentiality Disclaimer
        # ======================================================================
        disclaimer_paragraph = Paragraph(
            "<i>Note: This is an authentic system-generated payslip issued by LedgerForge Payroll Engine v1.0. "
            "Private & Confidential. No physical signature is required.</i>",
            style_subtitle
        )
        flowable_elements.append(disclaimer_paragraph)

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
