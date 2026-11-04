from decimal import Decimal, ROUND_HALF_UP
from datetime import date
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session

from app.models.invoice import Invoice, InvoiceItem, InvoicePayment, Client
from app.core.idempotency import IdempotencyGuard
from app.services.ledger_service import DoubleEntryLedgerService
from app.schemas.ledger_schema import (
    JournalEntryInsertionSchema,
    JournalLineInsertionSchema,
    JournalEntryReadSchema,
)

ACCOUNTS_RECEIVABLE_CODE = 1100
OPERATING_BANK_ACCOUNT_CODE = 1001
GST_OUTPUT_TAX_ACCOUNT_CODE = 2200
DEFAULT_REVENUE_ACCOUNT_CODE = 4001
TWO_DECIMAL_PLACES = Decimal("0.01")


class InvoiceNotEligibleForPostingException(ValueError):
    pass


class InvoicingLedgerPostingService:
    def __init__(
        self,
        database_session: Session,
        ledger_service_instance: Optional[DoubleEntryLedgerService] = None
    ):
        self.database_session = database_session
        self.ledger_service = ledger_service_instance or DoubleEntryLedgerService()

    @staticmethod
    def _quantize_decimal(amount_value: Any) -> Decimal:
        if amount_value is None:
            return Decimal("0.00")
        if not isinstance(amount_value, Decimal):
            amount_value = Decimal(str(amount_value))
        return amount_value.quantize(TWO_DECIMAL_PLACES, rounding=ROUND_HALF_UP)

    def post_invoice_issuance_to_ledger(
        self,
        invoice_record_identifier: str,
        authorized_user_identifier: str = "BILLING_SYSTEM"
    ) -> JournalEntryReadSchema:
        invoice_instance = (
            self.database_session.query(Invoice)
            .filter(Invoice.invoice_id == invoice_record_identifier)
            .first()
        )
        if not invoice_instance:
            raise KeyError(f"Invoice '{invoice_record_identifier}' does not exist.")

        invoice_current_status = str(invoice_instance.status).upper()
        if invoice_current_status in ["DRAFT", "CANCELLED"]:
            raise InvoiceNotEligibleForPostingException(
                f"Quarantine violation: Invoice '{invoice_record_identifier}' has status '{invoice_current_status}' "
                f"and is strictly prohibited from posting to the general ledger."
            )

        IdempotencyGuard.ensure_not_posted(
            record=invoice_instance,
            ledger_field_name="ledger_entry_id",
            resource_type="Invoice",
            resource_id=invoice_record_identifier,
            custom_error_class=ValueError,
        )

        total_receivable_amount = self._quantize_decimal(invoice_instance.total_amount)
        total_gst_liability_amount = self._quantize_decimal(invoice_instance.gst_amount)
        subtotal_revenue_amount = self._quantize_decimal(invoice_instance.subtotal)

        constructed_journal_lines: List[JournalLineInsertionSchema] = [
            JournalLineInsertionSchema(
                account_code=ACCOUNTS_RECEIVABLE_CODE,
                debit_amount=total_receivable_amount,
                credit_amount=Decimal("0.00"),
                line_description=f"Receivable for Invoice {invoice_instance.invoice_number}",
            )
        ]

        invoice_items_list = (
            self.database_session.query(InvoiceItem)
            .filter(InvoiceItem.invoice_id == invoice_record_identifier)
            .order_by(InvoiceItem.line_no.asc())
            .all()
        )

        if invoice_items_list:
            for item in invoice_items_list:
                item_amount = self._quantize_decimal(item.amount)
                item_revenue_account = item.revenue_account or invoice_instance.service_line_account or DEFAULT_REVENUE_ACCOUNT_CODE
                constructed_journal_lines.append(
                    JournalLineInsertionSchema(
                        account_code=item_revenue_account,
                        debit_amount=Decimal("0.00"),
                        credit_amount=item_amount,
                        line_description=f"{invoice_instance.invoice_number}: {item.description}",
                    )
                )
        else:
            revenue_account_code = invoice_instance.service_line_account or DEFAULT_REVENUE_ACCOUNT_CODE
            constructed_journal_lines.append(
                JournalLineInsertionSchema(
                    account_code=revenue_account_code,
                    debit_amount=Decimal("0.00"),
                    credit_amount=subtotal_revenue_amount,
                    line_description=f"Revenue for Invoice {invoice_instance.invoice_number}",
                )
            )

        if total_gst_liability_amount > Decimal("0.00"):
            constructed_journal_lines.append(
                JournalLineInsertionSchema(
                    account_code=GST_OUTPUT_TAX_ACCOUNT_CODE,
                    debit_amount=Decimal("0.00"),
                    credit_amount=total_gst_liability_amount,
                    line_description=f"GST Output Tax Payable on {invoice_instance.invoice_number}",
                )
            )

        journal_entry_payload = JournalEntryInsertionSchema(
            entry_date=invoice_instance.invoice_date,
            description=f"Sales Invoice {invoice_instance.invoice_number} to Client {invoice_instance.client_id}",
            source_type="INVOICE",
            source_id=invoice_instance.invoice_id,
            created_by=authorized_user_identifier,
            journal_lines=constructed_journal_lines,
        )

        created_ledger_entry = self.ledger_service.create_journal_entry(journal_entry_payload)
        invoice_instance.ledger_entry_id = created_ledger_entry.entry_id
        self.database_session.commit()

        return created_ledger_entry

    def post_invoice_payment_receipt_to_ledger(
        self,
        payment_record_identifier: str,
        target_bank_account_code: int = OPERATING_BANK_ACCOUNT_CODE,
        authorized_user_identifier: str = "COLLECTIONS_SYSTEM"
    ) -> JournalEntryReadSchema:
        payment_instance = (
            self.database_session.query(InvoicePayment)
            .filter(InvoicePayment.payment_id == payment_record_identifier)
            .first()
        )
        if not payment_instance:
            raise KeyError(f"Invoice payment '{payment_record_identifier}' does not exist.")

        IdempotencyGuard.ensure_not_posted(
            record=payment_instance,
            ledger_field_name="ledger_entry_id",
            resource_type="Payment",
            resource_id=payment_record_identifier,
            custom_error_class=ValueError,
        )

        associated_invoice = (
            self.database_session.query(Invoice)
            .filter(Invoice.invoice_id == payment_instance.invoice_id)
            .first()
        )
        if not associated_invoice:
            raise KeyError(f"Associated invoice '{payment_instance.invoice_id}' does not exist.")

        payment_monetary_amount = self._quantize_decimal(payment_instance.amount)

        constructed_journal_lines: List[JournalLineInsertionSchema] = [
            JournalLineInsertionSchema(
                account_code=target_bank_account_code,
                debit_amount=payment_monetary_amount,
                credit_amount=Decimal("0.00"),
                line_description=f"Cash receipt for {associated_invoice.invoice_number} via {payment_instance.payment_mode}",
            ),
            JournalLineInsertionSchema(
                account_code=ACCOUNTS_RECEIVABLE_CODE,
                debit_amount=Decimal("0.00"),
                credit_amount=payment_monetary_amount,
                line_description=f"Receivable reduction for {associated_invoice.invoice_number}",
            )
        ]

        journal_entry_payload = JournalEntryInsertionSchema(
            entry_date=payment_instance.payment_date,
            description=f"Payment Receipt {payment_instance.payment_id} for Invoice {associated_invoice.invoice_number}",
            source_type="INVOICE_PAYMENT",
            source_id=payment_instance.payment_id,
            created_by=authorized_user_identifier,
            journal_lines=constructed_journal_lines,
        )

        created_ledger_entry = self.ledger_service.create_journal_entry(journal_entry_payload)
        payment_instance.ledger_entry_id = created_ledger_entry.entry_id

        associated_invoice.amount_paid = self._quantize_decimal(associated_invoice.amount_paid) + payment_monetary_amount
        associated_invoice.balance_due = self._quantize_decimal(associated_invoice.total_amount) - self._quantize_decimal(associated_invoice.amount_paid)
        associated_invoice.last_payment_date = payment_instance.payment_date

        if associated_invoice.balance_due <= Decimal("0.00"):
            associated_invoice.balance_due = Decimal("0.00")
            associated_invoice.status = "PAID"
        else:
            associated_invoice.status = "PARTIALLY_PAID"

        self.database_session.commit()
        return created_ledger_entry

    def cancel_sent_invoice_with_reversal(
        self,
        invoice_record_identifier: str,
        cancellation_date: date,
        cancellation_justification: str,
        authorized_user_identifier: str = "BILLING_ADMIN"
    ) -> JournalEntryReadSchema:
        invoice_instance = (
            self.database_session.query(Invoice)
            .filter(Invoice.invoice_id == invoice_record_identifier)
            .first()
        )
        if not invoice_instance:
            raise KeyError(f"Invoice '{invoice_record_identifier}' does not exist.")

        if not invoice_instance.ledger_entry_id:
            invoice_instance.status = "CANCELLED"
            self.database_session.commit()
            raise ValueError(f"Invoice '{invoice_record_identifier}' had no posted ledger entry. Status updated to CANCELLED.")

        reversal_ledger_entry = self.ledger_service.reverse_journal_entry(
            target_entry_identifier=invoice_instance.ledger_entry_id,
            reversal_execution_date=cancellation_date,
            reversal_reason_justification=cancellation_justification,
            authorized_operator_identifier=authorized_user_identifier
        )

        invoice_instance.status = "CANCELLED"
        invoice_instance.balance_due = Decimal("0.00")
        self.database_session.commit()

        return reversal_ledger_entry
