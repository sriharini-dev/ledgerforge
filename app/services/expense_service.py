"""
Expense & Vendor Bill Lifecycle Service.
Implements the strict 3-stage state machine: SUBMITTED -> APPROVED -> PAID.
Enforces internal financial controls including Separation of Duties (Four-Eyes Principle)
and quarantine of unapproved bills against financial disbursement.
"""

from decimal import Decimal, ROUND_HALF_UP
from datetime import date, datetime
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session

from app.models.vendor import Vendor
from app.models.expense import Expense
from app.models.employee import Employee


TWO_DECIMAL_PLACES = Decimal("0.01")


# Custom business exceptions for clear auditability
class ExpenseBillNotFoundError(KeyError):
    """Raised when an expense bill identifier does not exist in the database."""
    pass


class InvalidExpenseStatusTransitionError(ValueError):
    """Raised when an illegal status transition is attempted on an expense bill."""
    pass


class UnapprovedBillPaymentException(ValueError):
    """Raised when attempting to disburse payment for a bill that has not been approved."""
    pass


class SeparationOfDutiesViolationException(PermissionError):
    """Raised when an employee attempts to approve an expense bill they submitted."""
    pass


class InvalidExpenseAmountException(ValueError):
    """Raised when amounts are negative or mathematically inconsistent."""
    pass


class ExpenseBillLifecycleService:
    """
    Manages the lifecycle, internal approvals, and state progression of vendor bills.
    """

    def __init__(self, database_session: Session):
        self.database_session = database_session

    @staticmethod
    def _quantize_decimal(value: Any) -> Decimal:
        if value is None:
            return Decimal("0.00")
        if not isinstance(value, Decimal):
            value = Decimal(str(value))
        return value.quantize(TWO_DECIMAL_PLACES, rounding=ROUND_HALF_UP)

    def submit_expense_bill(
        self,
        expense_id: str,
        vendor_id: str,
        expense_date: date,
        due_date: date,
        bill_reference: str,
        category_account: int,
        amount_excl_gst: Decimal,
        gst_rate_percent: Decimal,
        submitted_by: str,
        description: Optional[str] = None,
        department_id: Optional[str] = None,
    ) -> Expense:
        """
        Stage 1: Submit a new vendor bill into the system with SUBMITTED status.
        Validates amounts, active vendor status, and existence of the submitter.
        """
        # Validate Vendor exists and is active
        vendor = (
            self.database_session.query(Vendor)
            .filter(Vendor.vendor_id == vendor_id)
            .first()
        )
        if not vendor:
            raise KeyError(f"Vendor '{vendor_id}' does not exist.")
        if vendor.is_active != "Y":
            raise ValueError(f"Cannot submit bill for inactive vendor '{vendor_id}'.")

        # Validate Submitter exists
        submitter = (
            self.database_session.query(Employee)
            .filter(Employee.employee_id == submitted_by)
            .first()
        )
        if not submitter:
            raise KeyError(f"Submitter employee '{submitted_by}' does not exist.")

        # Amount validations
        amount_excl_gst = self._quantize_decimal(amount_excl_gst)
        gst_rate_percent = self._quantize_decimal(gst_rate_percent)
        if amount_excl_gst <= Decimal("0.00"):
            raise InvalidExpenseAmountException("Bill amount exclusive of GST must be strictly positive.")

        gst_amount = self._quantize_decimal(amount_excl_gst * gst_rate_percent / Decimal("100.00"))
        total_amount = self._quantize_decimal(amount_excl_gst + gst_amount)

        new_expense = Expense(
            expense_id=expense_id,
            expense_date=expense_date,
            category_account=category_account,
            vendor_id=vendor_id,
            bill_reference=bill_reference,
            description=description,
            department_id=department_id,
            amount_excl_gst=amount_excl_gst,
            gst_rate_percent=gst_rate_percent,
            gst_amount=gst_amount,
            total_amount=total_amount,
            due_date=due_date,
            status="SUBMITTED",
            submitted_by=submitted_by,
            approved_by=None,
            paid_date=None,
            payment_mode=None,
            ledger_entry_id=None,
            payment_ledger_entry_id=None,
            created_at=datetime.utcnow(),
        )

        self.database_session.add(new_expense)
        self.database_session.commit()
        self.database_session.refresh(new_expense)
        return new_expense

    def approve_expense_bill(
        self,
        expense_id: str,
        approver_employee_id: str
    ) -> Expense:
        """
        Stage 2: Manager approval of a submitted vendor bill.
        Enforces Separation of Duties: The approver cannot be the same person who submitted the bill.
        """
        expense = (
            self.database_session.query(Expense)
            .filter(Expense.expense_id == expense_id)
            .first()
        )
        if not expense:
            raise ExpenseBillNotFoundError(f"Expense bill '{expense_id}' not found.")

        # Guard 1: Verify bill is in SUBMITTED status
        if expense.status != "SUBMITTED":
            raise InvalidExpenseStatusTransitionError(
                f"Cannot approve bill '{expense_id}' because its status is '{expense.status}'. "
                f"Only bills with 'SUBMITTED' status can be approved."
            )

        # Guard 2: Separation of Duties (Four-Eyes Principle)
        if expense.submitted_by == approver_employee_id:
            raise SeparationOfDutiesViolationException(
                f"Internal Control Violation: Employee '{approver_employee_id}' created this bill "
                f"and is strictly prohibited from approving it (Separation of Duties)."
            )

        # Verify approver employee exists
        approver = (
            self.database_session.query(Employee)
            .filter(Employee.employee_id == approver_employee_id)
            .first()
        )
        if not approver:
            raise KeyError(f"Approver employee '{approver_employee_id}' does not exist.")

        expense.status = "APPROVED"
        expense.approved_by = approver_employee_id

        self.database_session.commit()
        self.database_session.refresh(expense)
        return expense

    def pay_expense_bill(
        self,
        expense_id: str,
        payment_date: date,
        payment_mode: str = "NEFT"
    ) -> Expense:
        """
        Stage 3: Disburse financial payment for an approved bill.
        Enforces Quarantine: An unapproved or submitted bill CANNOT be paid.
        """
        expense = (
            self.database_session.query(Expense)
            .filter(Expense.expense_id == expense_id)
            .first()
        )
        if not expense:
            raise ExpenseBillNotFoundError(f"Expense bill '{expense_id}' not found.")

        # Guard: Quarantine unapproved bills
        if expense.status != "APPROVED":
            raise UnapprovedBillPaymentException(
                f"Payment disbursement rejected: Bill '{expense_id}' is currently '{expense.status}'. "
                f"A bill cannot be paid before approval."
            )

        expense.status = "PAID"
        expense.paid_date = payment_date
        expense.payment_mode = payment_mode

        self.database_session.commit()
        self.database_session.refresh(expense)
        return expense
