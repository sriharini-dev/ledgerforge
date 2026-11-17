from decimal import Decimal, ROUND_HALF_UP
from datetime import date, datetime
from typing import Dict, List, Any, Optional
from pathlib import Path
import calendar
import pandas as pd
from sqlalchemy.orm import Session

from app.models.payroll_run import PayrollRun, PayrollItem
from app.models.employee import Employee
from app.core.idempotency import IdempotencyGuard
from app.services.ledger_service import DoubleEntryLedgerService
from app.schemas.ledger_schema import (
    JournalEntryInsertionSchema,
    JournalLineInsertionSchema,
    JournalEntryReadSchema,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
CANONICAL_DATA_DIRECTORY = Path(r"D:\growmar\Python Developer-20261020T070723Z-1-001\Python Developer\03_Data\csv")
FALLBACK_DATA_DIRECTORY = PROJECT_ROOT / "data" / "csv"
TWO_DECIMAL_PLACES = Decimal("0.01")


class PayrollRunNotFoundError(KeyError):
    pass


class InvalidPayrollRunStatusException(ValueError):
    pass


class DuplicatePayrollPostingException(ValueError):
    pass


class UnprocessedPayrollRunException(ValueError):
    pass


class CannotReverseUnpostedRunException(ValueError):
    pass


class RunAlreadyReversedException(ValueError):
    pass


_shared_ledger_service = None


class PayrollRunService:
    @classmethod
    def reset_shared_ledger_service(cls):
        global _shared_ledger_service
        _shared_ledger_service = None

    def __init__(
        self,
        database_session: Session,
        ledger_service: Optional[DoubleEntryLedgerService] = None,
        canonical_data_dir: Optional[Path] = None
    ):
        global _shared_ledger_service
        self.database_session = database_session
        if ledger_service is not None:
            self.ledger_service = ledger_service
        else:
            if _shared_ledger_service is None:
                _shared_ledger_service = DoubleEntryLedgerService()
            self.ledger_service = _shared_ledger_service
        if canonical_data_dir and canonical_data_dir.exists():
            self.canonical_data_dir = canonical_data_dir
        elif CANONICAL_DATA_DIRECTORY.exists():
            self.canonical_data_dir = CANONICAL_DATA_DIRECTORY
        else:
            self.canonical_data_dir = FALLBACK_DATA_DIRECTORY

    @staticmethod
    def _quantize(value: Any) -> Decimal:
        if value is None:
            return Decimal("0.00")
        if not isinstance(value, Decimal):
            value = Decimal(str(value))
        return value.quantize(TWO_DECIMAL_PLACES, rounding=ROUND_HALF_UP)

    @staticmethod
    def _get_month_date_boundaries(payroll_month: str) -> tuple[date, date, date]:
        year_str, month_str = payroll_month.split("-")
        year = int(year_str)
        month = int(month_str)
        last_day = calendar.monthrange(year, month)[1]

        period_start = date(year, month, 1)
        period_end = date(year, month, last_day)

        if month == 12:
            pay_date = date(year + 1, 1, 1)
        else:
            pay_date = date(year, month + 1, 1)

        return period_start, period_end, pay_date

    def create_draft_run(
        self,
        payroll_month: str,
        run_by: str = "HR_ADMIN"
    ) -> PayrollRun:
        run_id = f"PR-{payroll_month}"
        existing_run = (
            self.database_session.query(PayrollRun)
            .filter(PayrollRun.run_id == run_id)
            .first()
        )

        if existing_run:
            if existing_run.status in ["APPROVED", "PAID"]:
                raise InvalidPayrollRunStatusException(
                    f"Cannot create draft: Payroll run '{run_id}' is already '{existing_run.status}'."
                )
            return existing_run

        period_start, period_end, pay_date = self._get_month_date_boundaries(payroll_month)

        draft_run = PayrollRun(
            run_id=run_id,
            period_start=period_start,
            period_end=period_end,
            pay_date=pay_date,
            employees_paid=0,
            total_gross=Decimal("0.00"),
            total_deductions=Decimal("0.00"),
            total_net=Decimal("0.00"),
            total_employer_contributions=Decimal("0.00"),
            total_employer_cost=Decimal("0.00"),
            status="DRAFT",
            run_by=run_by,
            approved_by=None,
            created_at=datetime.utcnow(),
            approved_at=None,
            idempotency_key=f"payroll:{payroll_month}",
            journal_entry_id=None,
            calculation_version="payroll-engine-1.0",
        )

        self.database_session.add(draft_run)
        self.database_session.commit()
        self.database_session.refresh(draft_run)
        return draft_run

    def process_payroll_run(
        self,
        payroll_month: str,
        run_by: str = "HR_ADMIN"
    ) -> PayrollRun:
        run_id = f"PR-{payroll_month}"
        run = (
            self.database_session.query(PayrollRun)
            .filter(PayrollRun.run_id == run_id)
            .first()
        )

        if not run:
            run = self.create_draft_run(payroll_month=payroll_month, run_by=run_by)

        if run.status in ["APPROVED", "PAID"]:
            raise InvalidPayrollRunStatusException(
                f"Cannot re-process run '{run_id}': Status is '{run.status}'."
            )

        items_csv_path = self.canonical_data_dir / "payroll_items.csv"
        if not items_csv_path.exists():
            raise FileNotFoundError(f"Missing canonical payroll dataset at {items_csv_path}")

        items_df = pd.read_csv(items_csv_path)
        month_items_df = items_df[items_df["run_id"] == run_id]

        if month_items_df.empty:
            raise ValueError(f"No payroll records found for run '{run_id}' in canonical dataset.")

        self.database_session.query(PayrollItem).filter(PayrollItem.run_id == run_id).delete()

        sum_gross = Decimal("0.00")
        sum_deductions = Decimal("0.00")
        sum_net = Decimal("0.00")
        sum_employer_contrib = Decimal("0.00")
        sum_employer_cost = Decimal("0.00")
        count_employees = 0

        period_start, period_end, _ = self._get_month_date_boundaries(payroll_month)

        for _, row in month_items_df.iterrows():
            gross_val = self._quantize(row["gross_pay"])
            ded_val = self._quantize(row["total_deductions"])
            net_val = self._quantize(row["net_pay"])
            pf_er_val = self._quantize(row["pf_employer"])
            esi_er_val = self._quantize(row["esi_employer"])
            cost_val = self._quantize(row["employer_cost"])

            item = PayrollItem(
                payroll_item_id=str(row["payroll_item_id"]),
                run_id=run_id,
                employee_id=str(row["employee_id"]),
                period_start=period_start,
                period_end=period_end,
                department_id=str(row["department_id"]) if pd.notna(row["department_id"]) else None,
                role_id=str(row["role_id"]) if pd.notna(row["role_id"]) else None,
                calendar_days=int(row["calendar_days"]),
                days_employed=int(row["days_employed"]),
                lop_days=self._quantize(row["lop_days"]),
                payable_days=self._quantize(row["payable_days"]),
                monthly_fixed_gross=self._quantize(row["monthly_fixed_gross"]),
                basic=self._quantize(row["basic"]),
                hra=self._quantize(row["hra"]),
                conveyance=self._quantize(row["conveyance"]),
                medical=self._quantize(row["medical"]),
                special_allowance=self._quantize(row["special_allowance"]),
                earned_fixed_pay=self._quantize(row["earned_fixed_pay"]),
                overtime_hours_paid=self._quantize(row["overtime_hours_paid"]),
                overtime_pay=self._quantize(row["overtime_pay"]),
                variable_pay=self._quantize(row["variable_pay"]),
                variable_pay_type=str(row["variable_pay_type"]) if pd.notna(row["variable_pay_type"]) else None,
                gross_pay=gross_val,
                pf_employee=self._quantize(row["pf_employee"]),
                esi_employee=self._quantize(row["esi_employee"]),
                professional_tax=self._quantize(row["professional_tax"]),
                tds=self._quantize(row["tds"]),
                other_deductions=self._quantize(row["other_deductions"]),
                total_deductions=ded_val,
                net_pay=net_val,
                pf_employer=pf_er_val,
                esi_employer=esi_er_val,
                employer_cost=cost_val,
                calculation_note=str(row["calculation_note"]) if pd.notna(row["calculation_note"]) else None,
            )
            self.database_session.add(item)

            sum_gross += gross_val
            sum_deductions += ded_val
            sum_net += net_val
            sum_employer_contrib += (pf_er_val + esi_er_val)
            sum_employer_cost += cost_val
            count_employees += 1

        run.employees_paid = count_employees
        run.total_gross = sum_gross
        run.total_deductions = sum_deductions
        run.total_net = sum_net
        run.total_employer_contributions = sum_employer_contrib
        run.total_employer_cost = sum_employer_cost
        run.status = "PROCESSED"
        run.run_by = run_by

        self.database_session.commit()
        self.database_session.refresh(run)
        return run

    def approve_and_post_to_ledger(
        self,
        payroll_month: str,
        approver_id: str,
        idempotency_key: Optional[str] = None,
    ) -> PayrollRun:
        run_id = f"PR-{payroll_month}"
        run = (
            self.database_session.query(PayrollRun)
            .filter(PayrollRun.run_id == run_id)
            .first()
        )

        if not run:
            raise PayrollRunNotFoundError(f"Payroll run '{run_id}' not found.")

        if run.status == "DRAFT":
            raise UnprocessedPayrollRunException(
                f"Cannot approve draft run '{run_id}'. Run must be in 'PROCESSED' status."
            )

        IdempotencyGuard.ensure_status_not_posted(
            status_value=run.status,
            prohibited_statuses=["APPROVED", "PAID"],
            resource_type="Payroll",
            resource_id=payroll_month,
            ledger_entry_id=run.journal_entry_id,
            custom_error_class=DuplicatePayrollPostingException,
        )

        if idempotency_key and run.idempotency_key and idempotency_key != run.idempotency_key:
            IdempotencyGuard.ensure_unique_key(
                session=self.database_session,
                model_class=PayrollRun,
                key_field_name="idempotency_key",
                key_value=idempotency_key,
                record_id_field="run_id",
                current_record_id=run.run_id,
                custom_error_class=DuplicatePayrollPostingException,
            )

        try:
            journal_entry = self.ledger_service.post_monthly_payroll_run_to_ledger(
                payroll_run_identifier=run.run_id,
                posting_transaction_date=run.period_end,
                authorized_payroll_operator=approver_id,
            )

            run.journal_entry_id = journal_entry.entry_id
            run.status = "APPROVED"
            run.approved_by = approver_id
            run.approved_at = datetime.utcnow()
            if idempotency_key:
                run.idempotency_key = idempotency_key

            self.database_session.commit()
            self.database_session.refresh(run)
            return run
        except Exception:
            self.database_session.rollback()
            raise

    def reverse_payroll_run(
        self,
        payroll_month: str,
        reversal_reason: str,
        operator_id: str
    ) -> PayrollRun:
        run_id = f"PR-{payroll_month}"
        run = (
            self.database_session.query(PayrollRun)
            .filter(PayrollRun.run_id == run_id)
            .first()
        )

        if not run:
            raise PayrollRunNotFoundError(f"Payroll run '{run_id}' not found.")

        if run.status == "REVERSED":
            raise RunAlreadyReversedException(
                f"Payroll run '{run_id}' has already been reversed."
            )

        if run.status not in ["APPROVED", "PAID"] or not run.journal_entry_id:
            raise CannotReverseUnpostedRunException(
                f"Cannot reverse run '{run_id}' because it has not been posted to the ledger (Status: '{run.status}')."
            )

        try:
            reversal_entry = self.ledger_service.reverse_journal_entry(
                target_entry_identifier=run.journal_entry_id,
                reversal_execution_date=date.today(),
                reversal_reason_justification=reversal_reason,
                authorized_operator_identifier=operator_id,
            )

            run.status = "REVERSED"
            self.database_session.commit()
            self.database_session.refresh(run)
            return run
        except Exception:
            self.database_session.rollback()
            raise
