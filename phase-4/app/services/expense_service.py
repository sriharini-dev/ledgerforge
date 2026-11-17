from decimal import Decimal, ROUND_HALF_UP
from datetime import date, datetime
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session

from app.models.vendor import Vendor
from app.models.expense import Expense
from app.models.employee import Employee
from app.models.role import Role

TWO_DECIMAL_PLACES = Decimal("0.01")


class ExpenseBillNotFoundError(KeyError):
    pass


class InvalidExpenseStatusTransitionError(ValueError):
    pass


class UnapprovedBillPaymentException(ValueError):
    pass


class SeparationOfDutiesViolationException(PermissionError):
    pass


class UnauthorizedApproverRoleException(PermissionError):
    pass


class InvalidExpenseAmountException(ValueError):
    pass


class ExpenseBillLifecycleService:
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
        expense_id: Optional[str],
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
        if not expense_id:
            total_count = self.database_session.query(Expense).count()
            expense_id = f"EXP-{total_count + 1:05d}"

        vendor = (
            self.database_session.query(Vendor)
            .filter(Vendor.vendor_id == vendor_id)
            .first()
        )
        if not vendor:
            raise KeyError(f"Vendor '{vendor_id}' does not exist.")
        if vendor.is_active != "Y":
            raise ValueError(f"Cannot submit bill for inactive vendor '{vendor_id}'.")

        submitter = (
            self.database_session.query(Employee)
            .filter(Employee.employee_id == submitted_by)
            .first()
        )
        if not submitter:
            raise KeyError(f"Submitter employee '{submitted_by}' does not exist.")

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
        expense = (
            self.database_session.query(Expense)
            .filter(Expense.expense_id == expense_id)
            .first()
        )
        if not expense:
            raise ExpenseBillNotFoundError(f"Expense bill '{expense_id}' not found.")

        if expense.status != "SUBMITTED":
            raise InvalidExpenseStatusTransitionError(
                f"Cannot approve bill '{expense_id}' because its status is '{expense.status}'. "
                f"Only bills with 'SUBMITTED' status can be approved."
            )

        if expense.submitted_by == approver_employee_id:
            raise SeparationOfDutiesViolationException(
                f"Internal Control Violation: Employee '{approver_employee_id}' created this bill "
                f"and is strictly prohibited from approving it (Separation of Duties)."
            )

        approver = (
            self.database_session.query(Employee)
            .filter(Employee.employee_id == approver_employee_id)
            .first()
        )
        if not approver:
            raise KeyError(f"Approver employee '{approver_employee_id}' does not exist.")

        approver_role = (
            self.database_session.query(Role)
            .filter(Role.role_id == approver.role_id)
            .first()
        )
        allowed_keywords = ["manager", "head", "director", "vp", "lead", "officer", "chief"]
        role_title = approver_role.role_title.lower() if approver_role else ""
        if not any(keyword in role_title for keyword in allowed_keywords):
            raise UnauthorizedApproverRoleException(
                f"Unauthorized Approver: Employee '{approver_employee_id}' has role '{approver_role.role_title if approver_role else 'Unknown'}'. "
                f"Only designated managers, department heads, and directors can approve expense bills."
            )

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
        expense = (
            self.database_session.query(Expense)
            .filter(Expense.expense_id == expense_id)
            .first()
        )
        if not expense:
            raise ExpenseBillNotFoundError(f"Expense bill '{expense_id}' not found.")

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
