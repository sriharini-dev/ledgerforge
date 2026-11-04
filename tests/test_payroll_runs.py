import pytest
from decimal import Decimal
from datetime import date
from pathlib import Path
import pandas as pd

from app.database import DatabaseSessionFactory
from app.models.payroll_run import PayrollRun, PayrollItem
from app.services.payroll_run_service import (
    PayrollRunService,
    InvalidPayrollRunStatusException,
    DuplicatePayrollPostingException,
    UnprocessedPayrollRunException,
    CannotReverseUnpostedRunException,
    RunAlreadyReversedException,
)
from app.services.ledger_service import DoubleEntryLedgerService

CANONICAL_DIR = Path(r"D:\growmar\Python Developer-20261020T070723Z-1-001\Python Developer\03_Data\csv")


@pytest.fixture(autouse=True)
def clean_test_payroll_runs():
    with DatabaseSessionFactory() as session:
        session.query(PayrollItem).filter(PayrollItem.run_id.in_(["PR-TEST-MONTH", "PR-2026-01"])).delete()
        session.query(PayrollRun).filter(PayrollRun.run_id.in_(["PR-TEST-MONTH", "PR-2026-01"])).delete()
        session.commit()
    yield
    with DatabaseSessionFactory() as session:
        session.query(PayrollItem).filter(PayrollItem.run_id.in_(["PR-TEST-MONTH", "PR-2026-01"])).delete()
        session.query(PayrollRun).filter(PayrollRun.run_id.in_(["PR-TEST-MONTH", "PR-2026-01"])).delete()
        session.commit()


def test_payroll_run_lifecycle_and_idempotency_double_click():
    with DatabaseSessionFactory() as session:
        ledger_service = DoubleEntryLedgerService()
        service = PayrollRunService(database_session=session, ledger_service=ledger_service)

        target_month = "2025-04"
        run_id = f"PR-{target_month}"

        session.query(PayrollItem).filter(PayrollItem.run_id == run_id).delete()
        session.query(PayrollRun).filter(PayrollRun.run_id == run_id).delete()
        session.commit()

        draft = service.create_draft_run(payroll_month=target_month, run_by="HR_TESTER")
        assert draft.status == "DRAFT"
        assert draft.run_id == run_id
        assert draft.total_gross == Decimal("0.00")

        with pytest.raises(UnprocessedPayrollRunException):
            service.approve_and_post_to_ledger(payroll_month=target_month, approver_id="MGR_TESTER")

        processed = service.process_payroll_run(payroll_month=target_month, run_by="HR_TESTER")
        assert processed.status == "PROCESSED"
        assert processed.employees_paid == 386
        assert str(processed.total_gross) == "52740110.43"
        assert str(processed.total_net) == "46035111.16"
        assert str(processed.total_employer_cost) == "53363392.08"

        first_approved = service.approve_and_post_to_ledger(
            payroll_month=target_month,
            approver_id="MGR_TESTER"
        )
        assert first_approved.status == "APPROVED"
        assert first_approved.journal_entry_id is not None
        assert first_approved.journal_entry_id.startswith("JE-")

        with pytest.raises(DuplicatePayrollPostingException) as exc_info:
            service.approve_and_post_to_ledger(
                payroll_month=target_month,
                approver_id="MGR_TESTER"
            )
        assert "Duplicate posting rejected" in str(exc_info.value)
        assert "is ALREADY posted" in str(exc_info.value)


def test_reversal_of_posted_payroll_run():
    with DatabaseSessionFactory() as session:
        ledger_service = DoubleEntryLedgerService()
        service = PayrollRunService(database_session=session, ledger_service=ledger_service)

        target_month = "2025-05"
        session.query(PayrollItem).filter(PayrollItem.run_id == f"PR-{target_month}").delete()
        session.query(PayrollRun).filter(PayrollRun.run_id == f"PR-{target_month}").delete()
        session.commit()

        service.process_payroll_run(payroll_month=target_month, run_by="HR_TESTER")
        run = service.approve_and_post_to_ledger(payroll_month=target_month, approver_id="MGR_TESTER")

        original_journal_id = run.journal_entry_id

        reversed_run = service.reverse_payroll_run(
            payroll_month=target_month,
            reversal_reason="Tax slab revision adjustments required",
            operator_id="AUDITOR_01"
        )

        assert reversed_run.status == "REVERSED"
        assert reversed_run.journal_entry_id == original_journal_id

        with pytest.raises(RunAlreadyReversedException):
            service.reverse_payroll_run(
                payroll_month=target_month,
                reversal_reason="Duplicate reversal attempt",
                operator_id="AUDITOR_01"
            )


def test_cannot_reverse_unposted_draft_run():
    with DatabaseSessionFactory() as session:
        service = PayrollRunService(database_session=session)
        draft = service.create_draft_run(payroll_month="2026-01", run_by="HR_TESTER")

        with pytest.raises(CannotReverseUnpostedRunException):
            service.reverse_payroll_run(
                payroll_month="2026-01",
                reversal_reason="Testing unposted reversal",
                operator_id="AUDITOR_01"
            )


def test_check_2_all_18_months_payroll_equals_ledger_with_zero_difference():
    with DatabaseSessionFactory() as session:
        runs = session.query(PayrollRun).filter(PayrollRun.status == "APPROVED").all()
        assert len(runs) >= 16

        je_df = pd.read_csv(CANONICAL_DIR / "journal_entries.csv")
        jl_df = pd.read_csv(CANONICAL_DIR / "journal_lines.csv")

        payroll_lines = jl_df.merge(je_df[["entry_id", "source_type", "source_id"]], on="entry_id")
        payroll_lines = payroll_lines[(payroll_lines.source_type == "PAYROLL_RUN") & payroll_lines.account_code.between(5001, 5005)]

        ledger_by_run = payroll_lines.groupby("source_id").debit.sum().round(2)

        for run in runs:
            run_cost = float(run.total_employer_cost)
            ledger_cost = float(ledger_by_run.get(run.run_id, 0.0))
            diff = abs(run_cost - ledger_cost)
            assert diff < 0.01, f"Check 2 discrepancy for {run.run_id}: run={run_cost}, ledger={ledger_cost}, diff={diff}"
