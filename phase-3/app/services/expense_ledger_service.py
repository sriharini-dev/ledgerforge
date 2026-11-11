from decimal import Decimal, ROUND_HALF_UP
from datetime import date
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session

from app.models.expense import Expense
from app.models.vendor import Vendor
from app.core.idempotency import IdempotencyGuard
from app.services.ledger_service import DoubleEntryLedgerService
from app.schemas.ledger_schema import (
    JournalEntryInsertionSchema,
    JournalLineInsertionSchema,
    JournalEntryReadSchema,
)

ACCOUNTS_PAYABLE_CODE = 2001
OPERATING_BANK_ACCOUNT_CODE = 1001
GST_INPUT_CREDIT_ACCOUNT_CODE = 1200
DEFAULT_EXPENSE_ACCOUNT_CODE = 5101
TWO_DECIMAL_PLACES = Decimal("0.01")


class ExpenseNotEligibleForPostingException(ValueError):
    pass


class DuplicateExpensePostingException(ValueError):
    pass


class ExpenseLedgerPostingService:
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

    def post_approved_expense_to_ledger(
        self,
        expense_id: str,
        authorized_user_identifier: str = "FINANCE_APPROVAL_SYSTEM"
    ) -> JournalEntryReadSchema:
        expense = (
            self.database_session.query(Expense)
            .filter(Expense.expense_id == expense_id)
            .first()
        )
        if not expense:
            raise KeyError(f"Expense bill '{expense_id}' does not exist.")

        current_status = str(expense.status).upper()
        if current_status not in ["APPROVED", "PAID"]:
            raise ExpenseNotEligibleForPostingException(
                f"Quarantine violation: Expense bill '{expense_id}' has status '{current_status}'. "
                f"Only APPROVED or PAID bills can be posted to the general ledger."
            )

        IdempotencyGuard.ensure_not_posted(
            record=expense,
            ledger_field_name="ledger_entry_id",
            resource_type="Expense",
            resource_id=expense_id,
            custom_error_class=DuplicateExpensePostingException,
        )

        amount_excl_gst = self._quantize_decimal(expense.amount_excl_gst)
        gst_amount = self._quantize_decimal(expense.gst_amount)
        total_amount = self._quantize_decimal(expense.total_amount)

        constructed_journal_lines: List[JournalLineInsertionSchema] = []

        constructed_journal_lines.append(
            JournalLineInsertionSchema(
                account_code=expense.category_account or DEFAULT_EXPENSE_ACCOUNT_CODE,
                debit_amount=amount_excl_gst,
                credit_amount=Decimal("0.00"),
                line_description=expense.description or f"Expense {expense.bill_reference}",
                cost_center_department_id=expense.department_id,
            )
        )

        if gst_amount > Decimal("0.00"):
            constructed_journal_lines.append(
                JournalLineInsertionSchema(
                    account_code=GST_INPUT_CREDIT_ACCOUNT_CODE,
                    debit_amount=gst_amount,
                    credit_amount=Decimal("0.00"),
                    line_description=f"GST input credit on {expense.bill_reference}",
                    cost_center_department_id=None,
                )
            )

        constructed_journal_lines.append(
            JournalLineInsertionSchema(
                account_code=ACCOUNTS_PAYABLE_CODE,
                debit_amount=Decimal("0.00"),
                credit_amount=total_amount,
                line_description=f"Payable {expense.bill_reference}",
                cost_center_department_id=None,
            )
        )

        journal_entry_payload = JournalEntryInsertionSchema(
            entry_date=expense.expense_date,
            description=f"Vendor Bill {expense.bill_reference} from {expense.vendor_id}",
            source_type="EXPENSE_BILL",
            source_id=expense.expense_id,
            created_by=authorized_user_identifier,
            journal_lines=constructed_journal_lines,
        )

        created_ledger_entry = self.ledger_service.create_journal_entry(journal_entry_payload)
        expense.ledger_entry_id = created_ledger_entry.entry_id
        self.database_session.commit()

        return created_ledger_entry

    def post_expense_payment_to_ledger(
        self,
        expense_id: str,
        target_bank_account_code: int = OPERATING_BANK_ACCOUNT_CODE,
        authorized_user_identifier: str = "DISBURSEMENT_SYSTEM"
    ) -> JournalEntryReadSchema:
        expense = (
            self.database_session.query(Expense)
            .filter(Expense.expense_id == expense_id)
            .first()
        )
        if not expense:
            raise KeyError(f"Expense bill '{expense_id}' does not exist.")

        if expense.status != "PAID":
            raise ExpenseNotEligibleForPostingException(
                f"Cannot post payment for bill '{expense_id}': Status is '{expense.status}', expected 'PAID'."
            )

        IdempotencyGuard.ensure_not_posted(
            record=expense,
            ledger_field_name="payment_ledger_entry_id",
            resource_type="Payment for",
            resource_id=expense_id,
            custom_error_class=DuplicateExpensePostingException,
        )

        total_payment_amount = self._quantize_decimal(expense.total_amount)
        payment_posting_date = expense.paid_date or expense.due_date

        constructed_journal_lines: List[JournalLineInsertionSchema] = [
            JournalLineInsertionSchema(
                account_code=ACCOUNTS_PAYABLE_CODE,
                debit_amount=total_payment_amount,
                credit_amount=Decimal("0.00"),
                line_description=f"Payable cleared for {expense.bill_reference}",
                cost_center_department_id=None,
            ),
            JournalLineInsertionSchema(
                account_code=target_bank_account_code,
                debit_amount=Decimal("0.00"),
                credit_amount=total_payment_amount,
                line_description=f"Bank payment {expense.payment_mode or 'NEFT'} for {expense.bill_reference}",
                cost_center_department_id=None,
            )
        ]

        journal_entry_payload = JournalEntryInsertionSchema(
            entry_date=payment_posting_date,
            description=f"Disbursement for Bill {expense.bill_reference} to {expense.vendor_id}",
            source_type="EXPENSE_PAYMENT",
            source_id=expense.expense_id,
            created_by=authorized_user_identifier,
            journal_lines=constructed_journal_lines,
        )

        created_ledger_entry = self.ledger_service.create_journal_entry(journal_entry_payload)
        expense.payment_ledger_entry_id = created_ledger_entry.entry_id
        self.database_session.commit()

        return created_ledger_entry
