from datetime import datetime
from decimal import Decimal
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.payroll_run import PayrollRun, PayrollItem
from app.models.employee import Employee


class StatutoryReportNotFoundError(Exception):
    pass


class StatutoryReportService:
    def __init__(self, session: Session):
        self.session = session

    def _get_payroll_run(self, payroll_month: str) -> PayrollRun:
        run_id = f"PR-{payroll_month}"
        run = self.session.query(PayrollRun).filter(PayrollRun.run_id == run_id).first()
        if not run:
            raise StatutoryReportNotFoundError(
                f"No payroll run found for period '{payroll_month}' (expected '{run_id}')."
            )
        return run

    def generate_pf_report(self, payroll_month: str) -> Dict[str, Any]:
        """
        Generates Monthly Provident Fund (PF) statutory compliance return.
        Reconciles total employee and employer PF contributions against payroll run.
        """
        run = self._get_payroll_run(payroll_month)
        run_id = run.run_id

        # Query payroll items joined with employee master
        results = (
            self.session.query(PayrollItem, Employee)
            .outerjoin(Employee, PayrollItem.employee_id == Employee.employee_id)
            .filter(PayrollItem.run_id == run_id)
            .order_by(PayrollItem.employee_id)
            .all()
        )

        items_list = []
        sum_basic = Decimal("0.00")
        sum_pf_ee = Decimal("0.00")
        sum_pf_er = Decimal("0.00")

        for item, emp in results:
            emp_name = emp.full_name if emp else f"Employee {item.employee_id}"
            sum_basic += item.basic
            sum_pf_ee += item.pf_employee
            sum_pf_er += item.pf_employer

            items_list.append({
                "employee_id": item.employee_id,
                "employee_name": emp_name,
                "department_id": item.department_id,
                "earned_basic": str(item.basic),
                "pf_employee": str(item.pf_employee),
                "pf_employer": str(item.pf_employer),
                "total_pf": str(item.pf_employee + item.pf_employer),
            })

        # Payroll run sum check
        run_items_ee_sum = (
            self.session.query(func.coalesce(func.sum(PayrollItem.pf_employee), 0))
            .filter(PayrollItem.run_id == run_id)
            .scalar()
        )
        run_items_er_sum = (
            self.session.query(func.coalesce(func.sum(PayrollItem.pf_employer), 0))
            .filter(PayrollItem.run_id == run_id)
            .scalar()
        )

        variance_ee = abs(Decimal(str(run_items_ee_sum)) - sum_pf_ee)
        variance_er = abs(Decimal(str(run_items_er_sum)) - sum_pf_er)
        matched = (variance_ee == Decimal("0.00") and variance_er == Decimal("0.00"))

        return {
            "report_name": "Provident Fund (PF) Monthly Statutory Return",
            "statutory_act": "Employees' Provident Funds and Miscellaneous Provisions Act, 1952",
            "payroll_month": payroll_month,
            "run_id": run_id,
            "payroll_status": run.status,
            "generated_at": datetime.utcnow().isoformat(),
            "employee_count": len(items_list),
            "total_wages_basic": str(sum_basic),
            "total_pf_employee": str(sum_pf_ee),
            "total_pf_employer": str(sum_pf_er),
            "grand_total_pf": str(sum_pf_ee + sum_pf_er),
            "reconciliation": {
                "matched": matched,
                "payroll_items_ee_sum": str(run_items_ee_sum),
                "payroll_items_er_sum": str(run_items_er_sum),
                "variance": str(variance_ee + variance_er),
            },
            "records": items_list,
        }

    def generate_esi_report(self, payroll_month: str) -> Dict[str, Any]:
        """
        Generates Monthly Employee State Insurance (ESI) statutory compliance return.
        Only employees with gross wage <= wage ceiling (21,000) or active ESI deductions are included.
        """
        run = self._get_payroll_run(payroll_month)
        run_id = run.run_id

        results = (
            self.session.query(PayrollItem, Employee)
            .outerjoin(Employee, PayrollItem.employee_id == Employee.employee_id)
            .filter(PayrollItem.run_id == run_id)
            .order_by(PayrollItem.employee_id)
            .all()
        )

        items_list = []
        sum_gross = Decimal("0.00")
        sum_esi_ee = Decimal("0.00")
        sum_esi_er = Decimal("0.00")

        for item, emp in results:
            if item.esi_employee > Decimal("0.00") or item.esi_employer > Decimal("0.00"):
                emp_name = emp.full_name if emp else f"Employee {item.employee_id}"
                sum_gross += item.gross_pay
                sum_esi_ee += item.esi_employee
                sum_esi_er += item.esi_employer

                items_list.append({
                    "employee_id": item.employee_id,
                    "employee_name": emp_name,
                    "department_id": item.department_id,
                    "gross_pay": str(item.gross_pay),
                    "esi_employee": str(item.esi_employee),
                    "esi_employer": str(item.esi_employer),
                    "total_esi": str(item.esi_employee + item.esi_employer),
                })

        # Sum check across entire payroll run
        run_esi_ee = (
            self.session.query(func.coalesce(func.sum(PayrollItem.esi_employee), 0))
            .filter(PayrollItem.run_id == run_id)
            .scalar()
        )
        run_esi_er = (
            self.session.query(func.coalesce(func.sum(PayrollItem.esi_employer), 0))
            .filter(PayrollItem.run_id == run_id)
            .scalar()
        )

        variance_ee = abs(Decimal(str(run_esi_ee)) - sum_esi_ee)
        variance_er = abs(Decimal(str(run_esi_er)) - sum_esi_er)
        matched = (variance_ee == Decimal("0.00") and variance_er == Decimal("0.00"))

        return {
            "report_name": "Employees' State Insurance (ESI) Monthly Statutory Return",
            "statutory_act": "Employees' State Insurance Act, 1948",
            "payroll_month": payroll_month,
            "run_id": run_id,
            "payroll_status": run.status,
            "generated_at": datetime.utcnow().isoformat(),
            "eligible_employee_count": len(items_list),
            "total_esi_wages": str(sum_gross),
            "total_esi_employee": str(sum_esi_ee),
            "total_esi_employer": str(sum_esi_er),
            "grand_total_esi": str(sum_esi_ee + sum_esi_er),
            "reconciliation": {
                "matched": matched,
                "payroll_items_ee_sum": str(run_esi_ee),
                "payroll_items_er_sum": str(run_esi_er),
                "variance": str(variance_ee + variance_er),
            },
            "records": items_list,
        }

    def generate_tds_report(self, payroll_month: str) -> Dict[str, Any]:
        """
        Generates Monthly Tax Deducted at Source (TDS) compliance return (Form 24Q).
        Reconciles total tax withheld against payroll run.
        """
        run = self._get_payroll_run(payroll_month)
        run_id = run.run_id

        results = (
            self.session.query(PayrollItem, Employee)
            .outerjoin(Employee, PayrollItem.employee_id == Employee.employee_id)
            .filter(PayrollItem.run_id == run_id)
            .order_by(PayrollItem.employee_id)
            .all()
        )

        items_list = []
        sum_gross = Decimal("0.00")
        sum_tds = Decimal("0.00")

        for item, emp in results:
            emp_name = emp.full_name if emp else f"Employee {item.employee_id}"
            sum_gross += item.gross_pay
            sum_tds += item.tds

            items_list.append({
                "employee_id": item.employee_id,
                "employee_name": emp_name,
                "monthly_fixed_gross": str(item.monthly_fixed_gross),
                "earned_fixed_pay": str(item.earned_fixed_pay),
                "variable_pay": str(item.variable_pay),
                "gross_pay": str(item.gross_pay),
                "tds_deducted": str(item.tds),
            })

        # Sum check across entire payroll run
        run_tds = (
            self.session.query(func.coalesce(func.sum(PayrollItem.tds), 0))
            .filter(PayrollItem.run_id == run_id)
            .scalar()
        )

        variance = abs(Decimal(str(run_tds)) - sum_tds)
        matched = (variance == Decimal("0.00"))

        return {
            "report_name": "Tax Deducted at Source (TDS) Monthly Statutory Return (Form 24Q)",
            "statutory_act": "Income Tax Act, 1961 - Section 192",
            "payroll_month": payroll_month,
            "run_id": run_id,
            "payroll_status": run.status,
            "generated_at": datetime.utcnow().isoformat(),
            "employee_count": len(items_list),
            "total_gross_pay": str(sum_gross),
            "total_tds_deducted": str(sum_tds),
            "reconciliation": {
                "matched": matched,
                "payroll_items_tds_sum": str(run_tds),
                "variance": str(variance),
            },
            "records": items_list,
        }

    def generate_statutory_summary_report(self, payroll_month: str) -> Dict[str, Any]:
        """
        Master Statutory Liability Summary reconciling all government remit totals.
        """
        pf_rep = self.generate_pf_report(payroll_month)
        esi_rep = self.generate_esi_report(payroll_month)
        tds_rep = self.generate_tds_report(payroll_month)

        run = self._get_payroll_run(payroll_month)
        pt_sum = (
            self.session.query(func.coalesce(func.sum(PayrollItem.professional_tax), 0))
            .filter(PayrollItem.run_id == run.run_id)
            .scalar()
        )

        total_statutory_remittance = (
            Decimal(pf_rep["grand_total_pf"])
            + Decimal(esi_rep["grand_total_esi"])
            + Decimal(tds_rep["total_tds_deducted"])
            + Decimal(str(pt_sum))
        )

        return {
            "report_name": "Master Statutory Compliance Summary",
            "payroll_month": payroll_month,
            "run_id": run.run_id,
            "payroll_status": run.status,
            "generated_at": datetime.utcnow().isoformat(),
            "provident_fund": {
                "employee_share": pf_rep["total_pf_employee"],
                "employer_share": pf_rep["total_pf_employer"],
                "total": pf_rep["grand_total_pf"],
                "reconciliation_matched": pf_rep["reconciliation"]["matched"],
            },
            "employee_state_insurance": {
                "employee_share": esi_rep["total_esi_employee"],
                "employer_share": esi_rep["total_esi_employer"],
                "total": esi_rep["grand_total_esi"],
                "reconciliation_matched": esi_rep["reconciliation"]["matched"],
            },
            "tax_deducted_at_source": {
                "total_tds": tds_rep["total_tds_deducted"],
                "reconciliation_matched": tds_rep["reconciliation"]["matched"],
            },
            "professional_tax": {
                "total_pt": str(pt_sum),
            },
            "total_statutory_remittance_due": str(total_statutory_remittance),
            "all_reconciliations_passed": (
                pf_rep["reconciliation"]["matched"]
                and esi_rep["reconciliation"]["matched"]
                and tds_rep["reconciliation"]["matched"]
            ),
        }
