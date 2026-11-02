import pytest
from datetime import date
from decimal import Decimal

from app.database import DatabaseSessionFactory
from app.models.expense import Expense
from app.services.expense_service import ExpenseBillLifecycleService
from app.services.expense_ledger_service import (
    ExpenseLedgerPostingService,
    ExpenseNotEligibleForPostingException,
    ACCOUNTS_PAYABLE_CODE,
    OPERATING_BANK_ACCOUNT_CODE,
    GST_INPUT_CREDIT_ACCOUNT_CODE,
)


@pytest.fixture(autouse=True)
def clean_test_expenses():
    with DatabaseSessionFactory() as session:
        session.query(Expense).filter(Expense.expense_id.like("EXP-TEST%")).delete()
        session.commit()
    yield
    with DatabaseSessionFactory() as session:
        session.query(Expense).filter(Expense.expense_id.like("EXP-TEST%")).delete()
        session.commit()


def test_post_approved_bill_creates_balanced_accrual_entry():
    with DatabaseSessionFactory() as session:
        lifecycle_service = ExpenseBillLifecycleService(session)
        posting_service = ExpenseLedgerPostingService(session)

        test_bill_id = "EXP-TEST-POST-ACCRUAL-01"
        existing = session.query(Expense).filter(Expense.expense_id == test_bill_id).first()
        if existing:
            session.delete(existing)
            session.commit()

        bill = lifecycle_service.submit_expense_bill(
            expense_id=test_bill_id,
            vendor_id="V-001",
            expense_date=date(2025, 4, 5),
            due_date=date(2025, 4, 20),
            bill_reference="BILL-POST-01",
            category_account=5101,
            amount_excl_gst=Decimal("50000.00"),
            gst_rate_percent=Decimal("18.00"),
            submitted_by="EMP-0148",
            description="Office space lease",
            department_id="D09",
        )
        lifecycle_service.approve_expense_bill(test_bill_id, "EMP-0121")

        entry = posting_service.post_approved_expense_to_ledger(test_bill_id)

        assert entry is not None
        assert entry.total_debit_amount == Decimal("59000.00")
        assert entry.total_credit_amount == Decimal("59000.00")
        assert entry.total_debit_amount == entry.total_credit_amount

        line_accounts = {line.account_code: (line.debit_amount, line.credit_amount) for line in entry.journal_lines}
        assert 5101 in line_accounts
        assert line_accounts[5101] == (Decimal("50000.00"), Decimal("0.00"))
        assert GST_INPUT_CREDIT_ACCOUNT_CODE in line_accounts
        assert line_accounts[GST_INPUT_CREDIT_ACCOUNT_CODE] == (Decimal("9000.00"), Decimal("0.00"))
        assert ACCOUNTS_PAYABLE_CODE in line_accounts
        assert line_accounts[ACCOUNTS_PAYABLE_CODE] == (Decimal("0.00"), Decimal("59000.00"))


def test_payment_clears_payable_only_and_does_not_hit_expense_twice():
    with DatabaseSessionFactory() as session:
        lifecycle_service = ExpenseBillLifecycleService(session)
        posting_service = ExpenseLedgerPostingService(session)

        test_bill_id = "EXP-TEST-PAY-CLEAR-01"
        existing = session.query(Expense).filter(Expense.expense_id == test_bill_id).first()
        if existing:
            session.delete(existing)
            session.commit()

        lifecycle_service.submit_expense_bill(
            expense_id=test_bill_id,
            vendor_id="V-001",
            expense_date=date(2025, 4, 6),
            due_date=date(2025, 4, 20),
            bill_reference="BILL-PAY-CLEAR-01",
            category_account=5104,
            amount_excl_gst=Decimal("30000.00"),
            gst_rate_percent=Decimal("18.00"),
            submitted_by="EMP-0148",
            description="AWS Infrastructure",
            department_id="D09",
        )
        lifecycle_service.approve_expense_bill(test_bill_id, "EMP-0121")
        posting_service.post_approved_expense_to_ledger(test_bill_id)

        lifecycle_service.pay_expense_bill(test_bill_id, payment_date=date(2025, 4, 18), payment_mode="NEFT")

        pay_entry = posting_service.post_expense_payment_to_ledger(test_bill_id)

        assert pay_entry is not None
        assert pay_entry.total_debit_amount == Decimal("35400.00")
        assert pay_entry.total_credit_amount == Decimal("35400.00")

        line_accounts = {line.account_code: (line.debit_amount, line.credit_amount) for line in pay_entry.journal_lines}

        assert ACCOUNTS_PAYABLE_CODE in line_accounts
        assert line_accounts[ACCOUNTS_PAYABLE_CODE] == (Decimal("35400.00"), Decimal("0.00"))

        assert OPERATING_BANK_ACCOUNT_CODE in line_accounts
        assert line_accounts[OPERATING_BANK_ACCOUNT_CODE] == (Decimal("0.00"), Decimal("35400.00"))

        expense_accounts_in_payment = [code for code in line_accounts if 5000 <= code <= 5999]
        assert len(expense_accounts_in_payment) == 0


def test_quarantine_submitted_bill_refuses_to_post():
    with DatabaseSessionFactory() as session:
        lifecycle_service = ExpenseBillLifecycleService(session)
        posting_service = ExpenseLedgerPostingService(session)

        test_bill_id = "EXP-TEST-QUARANTINE-01"
        existing = session.query(Expense).filter(Expense.expense_id == test_bill_id).first()
        if existing:
            session.delete(existing)
            session.commit()

        lifecycle_service.submit_expense_bill(
            expense_id=test_bill_id,
            vendor_id="V-001",
            expense_date=date(2025, 4, 7),
            due_date=date(2025, 4, 21),
            bill_reference="BILL-QUAR-01",
            category_account=5101,
            amount_excl_gst=Decimal("15000.00"),
            gst_rate_percent=Decimal("18.00"),
            submitted_by="EMP-0148",
            description="Office stationery",
            department_id="D09",
        )

        with pytest.raises(ExpenseNotEligibleForPostingException) as exc_info:
            posting_service.post_approved_expense_to_ledger(test_bill_id)

        assert "Quarantine violation" in str(exc_info.value)
