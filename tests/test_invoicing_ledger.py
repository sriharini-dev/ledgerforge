from decimal import Decimal
from datetime import date, datetime
import pytest
from sqlalchemy.orm import Session

from app.database import DatabaseSessionFactory
from app.models.invoice import Client, Invoice, InvoiceItem, InvoicePayment
from app.services.invoicing_ledger_service import (
    InvoicingLedgerPostingService,
    InvoiceNotEligibleForPostingException,
)
from app.services.receivables_service import AccountsReceivableReportService


@pytest.fixture
def database_session():
    session = DatabaseSessionFactory()
    session.query(InvoicePayment).filter(InvoicePayment.payment_id.like('PAY-TEST-%')).delete(synchronize_session=False)
    session.query(Invoice).filter(Invoice.invoice_id.like('INV-TEST-%')).delete(synchronize_session=False)
    session.commit()
    yield session
    session.rollback()
    session.query(InvoicePayment).filter(InvoicePayment.payment_id.like('PAY-TEST-%')).delete(synchronize_session=False)
    session.query(Invoice).filter(Invoice.invoice_id.like('INV-TEST-%')).delete(synchronize_session=False)
    session.commit()
    session.close()


def test_draft_invoice_is_quarantined_and_refuses_to_post(database_session):
    posting_service = InvoicingLedgerPostingService(database_session)

    draft_invoice = (
        database_session.query(Invoice)
        .filter(Invoice.status == "DRAFT")
        .first()
    )
    if not draft_invoice:
        draft_invoice = Invoice(
            invoice_id="INV-TEST-DRAFT",
            invoice_number="INV-DRAFT-001",
            client_id="CL-0001",
            invoice_date=date(2025, 4, 1),
            due_date=date(2025, 5, 1),
            subtotal=Decimal("10000.00"),
            gst_rate_percent=Decimal("18.00"),
            gst_amount=Decimal("1800.00"),
            total_amount=Decimal("11800.00"),
            amount_paid=Decimal("0.00"),
            balance_due=Decimal("11800.00"),
            status="DRAFT",
        )
        database_session.add(draft_invoice)
        database_session.commit()

    with pytest.raises(InvoiceNotEligibleForPostingException) as exception_context:
        posting_service.post_invoice_issuance_to_ledger(draft_invoice.invoice_id)

    assert "strictly prohibited from posting" in str(exception_context.value)
    assert "DRAFT" in str(exception_context.value)


def test_cancelled_invoice_refuses_to_post(database_session):
    posting_service = InvoicingLedgerPostingService(database_session)

    cancelled_invoice = (
        database_session.query(Invoice)
        .filter(Invoice.status == "CANCELLED")
        .first()
    )
    if not cancelled_invoice:
        cancelled_invoice = Invoice(
            invoice_id="INV-TEST-CANCELLED",
            invoice_number="INV-CANC-001",
            client_id="CL-0001",
            invoice_date=date(2025, 4, 1),
            due_date=date(2025, 5, 1),
            subtotal=Decimal("5000.00"),
            gst_rate_percent=Decimal("18.00"),
            gst_amount=Decimal("900.00"),
            total_amount=Decimal("5900.00"),
            amount_paid=Decimal("0.00"),
            balance_due=Decimal("5900.00"),
            status="CANCELLED",
        )
        database_session.add(cancelled_invoice)
        database_session.commit()

    with pytest.raises(InvoiceNotEligibleForPostingException) as exception_context:
        posting_service.post_invoice_issuance_to_ledger(cancelled_invoice.invoice_id)

    assert "strictly prohibited from posting" in str(exception_context.value)
    assert "CANCELLED" in str(exception_context.value)


def test_payment_receipt_reduces_invoice_balance_due(database_session):
    posting_service = InvoicingLedgerPostingService(database_session)

    test_invoice = Invoice(
        invoice_id="INV-TEST-FLOW-01",
        invoice_number="INV-FLOW-001",
        client_id="CL-0001",
        invoice_date=date(2025, 4, 15),
        due_date=date(2025, 5, 15),
        subtotal=Decimal("100000.00"),
        gst_rate_percent=Decimal("18.00"),
        gst_amount=Decimal("18000.00"),
        total_amount=Decimal("118000.00"),
        amount_paid=Decimal("0.00"),
        balance_due=Decimal("118000.00"),
        status="SENT",
    )
    database_session.add(test_invoice)
    database_session.commit()

    invoice_entry = posting_service.post_invoice_issuance_to_ledger(test_invoice.invoice_id)
    assert invoice_entry.entry_id.startswith("JE-")
    assert invoice_entry.total_debit_amount == Decimal("118000.00")
    assert invoice_entry.total_credit_amount == Decimal("118000.00")

    test_payment = InvoicePayment(
        payment_id="PAY-TEST-001",
        invoice_id=test_invoice.invoice_id,
        payment_date=date(2025, 4, 25),
        amount=Decimal("50000.00"),
        payment_mode="NEFT",
    )
    database_session.add(test_payment)
    database_session.commit()

    payment_entry = posting_service.post_invoice_payment_receipt_to_ledger(test_payment.payment_id)
    assert payment_entry.entry_id.startswith("JE-")
    assert payment_entry.total_debit_amount == Decimal("50000.00")
    assert payment_entry.total_credit_amount == Decimal("50000.00")

    database_session.refresh(test_invoice)
    assert test_invoice.amount_paid == Decimal("50000.00")
    assert test_invoice.balance_due == Decimal("68000.00")
    assert test_invoice.status == "PARTIALLY_PAID"

    test_final_payment = InvoicePayment(
        payment_id="PAY-TEST-002",
        invoice_id=test_invoice.invoice_id,
        payment_date=date(2025, 4, 30),
        amount=Decimal("68000.00"),
        payment_mode="RTGS",
    )
    database_session.add(test_final_payment)
    database_session.commit()

    posting_service.post_invoice_payment_receipt_to_ledger(test_final_payment.payment_id)
    database_session.refresh(test_invoice)
    assert test_invoice.amount_paid == Decimal("118000.00")
    assert test_invoice.balance_due == Decimal("0.00")
    assert test_invoice.status == "PAID"


def test_cancellation_of_posted_invoice_issues_reversing_entry(database_session):
    posting_service = InvoicingLedgerPostingService(database_session)

    test_invoice = Invoice(
        invoice_id="INV-TEST-CANCEL-FLOW",
        invoice_number="INV-CANC-FLOW-01",
        client_id="CL-0001",
        invoice_date=date(2025, 4, 10),
        due_date=date(2025, 5, 10),
        subtotal=Decimal("20000.00"),
        gst_rate_percent=Decimal("18.00"),
        gst_amount=Decimal("3600.00"),
        total_amount=Decimal("23600.00"),
        amount_paid=Decimal("0.00"),
        balance_due=Decimal("23600.00"),
        status="SENT",
    )
    database_session.add(test_invoice)
    database_session.commit()

    created_entry = posting_service.post_invoice_issuance_to_ledger(test_invoice.invoice_id)
    assert test_invoice.ledger_entry_id == created_entry.entry_id

    reversal_entry = posting_service.cancel_sent_invoice_with_reversal(
        invoice_record_identifier=test_invoice.invoice_id,
        cancellation_date=date(2025, 4, 12),
        cancellation_justification="Client contract terminated prior to service delivery"
    )

    assert reversal_entry.source_type == "REVERSAL"
    assert reversal_entry.source_id == created_entry.entry_id
    assert reversal_entry.total_debit_amount == Decimal("23600.00")
    assert reversal_entry.total_credit_amount == Decimal("23600.00")

    database_session.refresh(test_invoice)
    assert test_invoice.status == "CANCELLED"
    assert test_invoice.balance_due == Decimal("0.00")


def test_accounts_receivable_summary_correct_for_clients(database_session):
    report_service = AccountsReceivableReportService(database_session)
    client_summary = report_service.generate_client_receivables_summary_list()

    assert len(client_summary) >= 3
    for client_data in client_summary[:3]:
        assert client_data["client_id"].startswith("CL-")
        assert client_data["client_name"] is not None
        assert client_data["total_outstanding_balance"] >= Decimal("0.00")
        assert client_data["open_invoice_count"] >= 1
