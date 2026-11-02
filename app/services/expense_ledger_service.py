"""
Expense & Vendor Bill Ledger Posting Service.
Translates operational expense bills into formal double-entry General Ledger postings.
Reuses the Task 10 posting architecture to ensure:
1. Accrual Posting: Debits Expense Category (5xxx) + GST Input Credit (1200), Credits Accounts Payable (2001).
2. Payment Posting: Debits Accounts Payable (2001), Credits Bank (1001).
3. No Double Counting: Payment exclusively clears the payable liability without hitting expense accounts again.
"""

from decimal import Decimal, ROUND_HALF_UP
from datetime import date
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session

from app.models.expense import Expense
from app.models.vendor import Vendor
from app.services.ledger_service import DoubleEntryLedgerService
from app.schemas.ledger_schema import (
    JournalEntryInsertionSchema,
    JournalLineInsertionSchema,
    JournalEntryReadSchema,
)

# Standard Chart of Accounts mapping
ACCOUNTS_PAYABLE_CODE = 2001
OPERATING_BANK_ACCOUNT_CODE = 1001
GST_INPUT_CREDIT_ACCOUNT_CODE = 1200
DEFAULT_EXPENSE_ACCOUNT_CODE = 5101
TWO_DECIMAL_PLACES = Decimal("0.01")


class ExpenseNotEligibleForPostingException(ValueError):
    """Raised when an expense is in an invalid status (e.g., SUBMITTED or REJECTED) for posting."""
    pass


class DuplicateExpensePostingException(ValueError):
    """Raised when an expense bill or payment has already been posted to the General Ledger."""
    pass


class ExpenseLedgerPostingService:
    """
    Handles dual-sided General Ledger posting for vendor expenses:
    Phase 1: Accrual recognition upon manager approval.
    Phase 2: Liability settlement upon payment disbursement.
    """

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
        """
        Post an APPROVED expense bill to the General Ledger (Accrual Entry).
        
        Accounting Entry:
            DEBIT   Category Account (5xxx)     -> amount_excl_gst  [Expense Recognized]
            DEBIT   GST Input Credit (1200)     -> gst_amount       [Tax Credit Claim]
            CREDIT  Accounts Payable (2001)     -> total_amount     [Vendor Liability Established]
        """
        expense = (
            self.database_session.query(Expense)
            .filter(Expense.expense_id == expense_id)
            .first()
        )
        if not expense:
            raise KeyError(f"Expense bill '{expense_id}' does not exist.")

        # Guard 1: Quarantine unapproved bills
        current_status = str(expense.status).upper()
        if current_status not in ["APPROVED", "PAID"]:
            raise ExpenseNotEligibleForPostingException(
                f"Quarantine violation: Expense bill '{expense_id}' has status '{current_status}'. "
                f"Only APPROVED or PAID bills can be posted to the general ledger."
            )

        # Guard 2: Prevent duplicate bill posting
        if expense.ledger_entry_id:
            raise DuplicateExpensePostingException(
                f"Duplicate posting rejected: Expense '{expense_id}' has already been posted "
                f"under ledger entry '{expense.ledger_entry_id}'."
            )

        amount_excl_gst = self._quantize_decimal(expense.amount_excl_gst)
        gst_amount = self._quantize_decimal(expense.gst_amount)
        total_amount = self._quantize_decimal(expense.total_amount)

        constructed_journal_lines: List[JournalLineInsertionSchema] = []

        # Line 1: Debit right expense category account
        constructed_journal_lines.append(
            JournalLineInsertionSchema(
                account_code=expense.category_account or DEFAULT_EXPENSE_ACCOUNT_CODE,
                debit_amount=amount_excl_gst,
                credit_amount=Decimal("0.00"),
                line_description=expense.description or f"Expense {expense.bill_reference}",
                cost_center_department_id=expense.department_id,
            )
        )

        # Line 2: Debit GST input tax credit account (if GST applies)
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

        # Line 3: Credit Accounts Payable (liability to vendor)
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
        """
        Post the payment disbursement for an expense bill to the General Ledger (Settlement Entry).
        
        Accounting Entry:
            DEBIT   Accounts Payable (2001)     -> total_amount     [Liability Extinguished]
            CREDIT  Operating Bank (1001)       -> total_amount     [Cash Outflow]
            
        Golden Rule: Expense accounts are NEVER touched here.
        This guarantees the payable is cleared and the expense is NOT counted twice!
        """
        expense = (
            self.database_session.query(Expense)
            .filter(Expense.expense_id == expense_id)
            .first()
        )
        if not expense:
            raise KeyError(f"Expense bill '{expense_id}' does not exist.")

        # Guard 1: Verify bill is PAID
        if expense.status != "PAID":
            raise ExpenseNotEligibleForPostingException(
                f"Cannot post payment for bill '{expense_id}': Status is '{expense.status}', expected 'PAID'."
            )

        # Guard 2: Prevent duplicate payment posting
        if expense.payment_ledger_entry_id:
            raise DuplicateExpensePostingException(
                f"Duplicate payment posting rejected: Payment for '{expense_id}' already posted "
                f"under ledger entry '{expense.payment_ledger_entry_id}'."
            )

        total_payment_amount = self._quantize_decimal(expense.total_amount)
        payment_posting_date = expense.paid_date or expense.due_date

        constructed_journal_lines: List[JournalLineInsertionSchema] = [
            # Line 1: Debit Accounts Payable (clearing the liability)
            JournalLineInsertionSchema(
                account_code=ACCOUNTS_PAYABLE_CODE,
                debit_amount=total_payment_amount,
                credit_amount=Decimal("0.00"),
                line_description=f"Payable cleared for {expense.bill_reference}",
                cost_center_department_id=None,
            ),
            # Line 2: Credit Operating Bank Account (money leaves the bank)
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
