from decimal import Decimal
from datetime import date
from typing import List, Dict, Any
import pytest

from app.schemas.ledger_schema import (
    JournalEntryInsertionSchema,
    JournalLineInsertionSchema,
)
from app.services.ledger_service import (
    DoubleEntryLedgerService,
    UnbalancedJournalEntryException,
    ImmutableLedgerModificationException,
    NonExistentAccountCodeException,
)


@pytest.fixture
def ledger_service_instance():
    return DoubleEntryLedgerService()


def test_balanced_journal_entry_creation_succeeds(ledger_service_instance):
    valid_payload = JournalEntryInsertionSchema(
        entry_date=date(2025, 4, 15),
        description="Office Supplies Purchased via Operating Bank Account",
        source_type="MANUAL",
        source_id="TEST-001",
        created_by="TEST_USER",
        journal_lines=[
            JournalLineInsertionSchema(
                account_code=5112,
                debit_amount=Decimal("15000.00"),
                credit_amount=Decimal("0.00"),
                line_description="Office stationery and supplies expense"
            ),
            JournalLineInsertionSchema(
                account_code=1001,
                debit_amount=Decimal("0.00"),
                credit_amount=Decimal("15000.00"),
                line_description="Payment disbursed from operating bank account"
            ),
        ]
    )

    created_entry = ledger_service_instance.create_journal_entry(valid_payload)
    assert created_entry.entry_id.startswith("JE-")
    assert created_entry.status == "POSTED"
    assert created_entry.total_debit_amount == Decimal("15000.00")
    assert created_entry.total_credit_amount == Decimal("15000.00")
    assert len(created_entry.journal_lines) == 2


def test_unbalanced_journal_entry_is_refused_with_error(ledger_service_instance):
    unbalanced_payload = JournalEntryInsertionSchema(
        entry_date=date(2025, 4, 15),
        description="Unbalanced Fraudulent Entry Attempt",
        source_type="MANUAL",
        source_id="TEST-BAD-01",
        created_by="TEST_USER",
        journal_lines=[
            JournalLineInsertionSchema(
                account_code=5112,
                debit_amount=Decimal("15000.00"),
                credit_amount=Decimal("0.00"),
            ),
            JournalLineInsertionSchema(
                account_code=1001,
                debit_amount=Decimal("0.00"),
                credit_amount=Decimal("14000.00"),
            ),
        ]
    )

    with pytest.raises(UnbalancedJournalEntryException) as exception_context:
        ledger_service_instance.create_journal_entry(unbalanced_payload)

    assert "Unbalanced journal entry refused" in str(exception_context.value)
    assert "Imbalance difference: 1000.00" in str(exception_context.value)


def test_non_existent_account_code_is_refused(ledger_service_instance):
    invalid_account_payload = JournalEntryInsertionSchema(
        entry_date=date(2025, 4, 15),
        description="Transaction with Fake Account Code",
        source_type="MANUAL",
        created_by="TEST_USER",
        journal_lines=[
            JournalLineInsertionSchema(
                account_code=99999,
                debit_amount=Decimal("500.00"),
                credit_amount=Decimal("0.00"),
            ),
            JournalLineInsertionSchema(
                account_code=1001,
                debit_amount=Decimal("0.00"),
                credit_amount=Decimal("500.00"),
            ),
        ]
    )

    with pytest.raises(NonExistentAccountCodeException) as exception_context:
        ledger_service_instance.create_journal_entry(invalid_account_payload)

    assert "Account code 99999 does not exist" in str(exception_context.value)


def test_posted_journal_entry_cannot_be_modified(ledger_service_instance):
    with pytest.raises(ImmutableLedgerModificationException) as exception_context:
        ledger_service_instance.attempt_modify_posted_journal_entry(
            entry_identifier="JE-000001",
            modification_payload={"description": "Tampered description"}
        )

    assert "strictly immutable" in str(exception_context.value)
    assert "Accounting standards forbid in-place modifications" in str(exception_context.value)


def test_reversing_entry_creates_balanced_opposite_lines(ledger_service_instance):
    original_payload = JournalEntryInsertionSchema(
        entry_date=date(2025, 4, 10),
        description="Client Advisory Retainer Received in Bank",
        source_type="MANUAL",
        created_by="FIN_USER",
        journal_lines=[
            JournalLineInsertionSchema(
                account_code=1001,
                debit_amount=Decimal("50000.00"),
                credit_amount=Decimal("0.00"),
            ),
            JournalLineInsertionSchema(
                account_code=4001,
                debit_amount=Decimal("0.00"),
                credit_amount=Decimal("50000.00"),
            ),
        ]
    )
    original_entry = ledger_service_instance.create_journal_entry(original_payload)

    reversal_entry = ledger_service_instance.reverse_journal_entry(
        target_entry_identifier=original_entry.entry_id,
        reversal_execution_date=date(2025, 4, 11),
        reversal_reason_justification="Erroneous deposit allocated to wrong project code",
        authorized_operator_identifier="AUDITOR"
    )

    assert reversal_entry.entry_id != original_entry.entry_id
    assert reversal_entry.source_type == "REVERSAL"
    assert reversal_entry.source_id == original_entry.entry_id
    assert reversal_entry.total_debit_amount == Decimal("50000.00")
    assert reversal_entry.total_credit_amount == Decimal("50000.00")

    reversal_lines = reversal_entry.journal_lines
    bank_line = [line for line in reversal_lines if line.account_code == 1001][0]
    income_line = [line for line in reversal_lines if line.account_code == 4001][0]

    assert bank_line.credit_amount == Decimal("50000.00")
    assert bank_line.debit_amount == Decimal("0.00")
    assert income_line.debit_amount == Decimal("50000.00")
    assert income_line.credit_amount == Decimal("0.00")


def test_account_balance_as_of_date_computes_correctly(ledger_service_instance):
    balance_report = ledger_service_instance.calculate_account_balance_as_of_date(
        target_account_code=1001,
        effective_as_of_date=date(2025, 4, 30)
    )

    assert balance_report.account_code == 1001
    assert balance_report.normal_balance == "DEBIT"
    assert balance_report.total_debit_amount >= Decimal("0.00")
    assert balance_report.total_credit_amount >= Decimal("0.00")
    assert balance_report.net_account_balance == balance_report.total_debit_amount - balance_report.total_credit_amount


def test_post_monthly_payroll_run_to_ledger(ledger_service_instance):
    payroll_posting = ledger_service_instance.post_monthly_payroll_run_to_ledger(
        payroll_run_identifier="PR-2025-04",
        posting_transaction_date=date(2025, 4, 30),
        authorized_payroll_operator="AUTO_PAYROLL"
    )

    assert payroll_posting.entry_id.startswith("JE-")
    assert payroll_posting.source_type == "PAYROLL_RUN"
    assert payroll_posting.source_id == "PR-2025-04"
    assert payroll_posting.status == "POSTED"
    assert payroll_posting.total_debit_amount == payroll_posting.total_credit_amount

    line_accounts = {line.account_code for line in payroll_posting.journal_lines}
    assert 5001 in line_accounts
    assert 5004 in line_accounts
    assert 2100 in line_accounts
    assert 2110 in line_accounts
