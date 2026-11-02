"""
Unit Tests for Expense Bill Lifecycle & Separation of Duties (Task 11 Phase 3).
Verifies that:
1. Bills transition smoothly through SUBMITTED -> APPROVED -> PAID.
2. A bill cannot be paid before approval.
3. Separation of duties prevents the creator from approving their own bill.
"""

import pytest
from datetime import date
from decimal import Decimal

from app.database import DatabaseSessionFactory
from app.models.vendor import Vendor
from app.models.expense import Expense
from app.services.expense_service import (
    ExpenseBillLifecycleService,
    UnapprovedBillPaymentException,
    SeparationOfDutiesViolationException,
    InvalidExpenseStatusTransitionError,
)


@pytest.fixture(autouse=True)
def clean_test_expenses():
    """Ensure test expenses are removed before and after each test run."""
    with DatabaseSessionFactory() as session:
        session.query(Expense).filter(Expense.expense_id.like("EXP-TEST%")).delete()
        session.commit()
    yield
    with DatabaseSessionFactory() as session:
        session.query(Expense).filter(Expense.expense_id.like("EXP-TEST%")).delete()
        session.commit()


@pytest.fixture
def lifecycle_service():
    with DatabaseSessionFactory() as session:
        yield ExpenseBillLifecycleService(session)


def test_bill_cannot_be_paid_before_approval(lifecycle_service):
    """
    Completion Checklist Item:
    [X] A bill cannot be paid before approval.
    """
    with DatabaseSessionFactory() as session:
        service = ExpenseBillLifecycleService(session)

        # 1. Submit a fresh bill
        test_bill_id = "EXP-TEST-UNAPPROVED-01"
        # Cleanup if exists
        existing = session.query(Expense).filter(Expense.expense_id == test_bill_id).first()
        if existing:
            session.delete(existing)
            session.commit()

        service.submit_expense_bill(
            expense_id=test_bill_id,
            vendor_id="V-001",
            expense_date=date(2025, 4, 1),
            due_date=date(2025, 4, 15),
            bill_reference="TEST-REF-9999",
            category_account=5101,
            amount_excl_gst=Decimal("10000.00"),
            gst_rate_percent=Decimal("18.00"),
            submitted_by="EMP-0148",
            description="Office desk purchase",
            department_id="D09",
        )

        # Verify initial status is SUBMITTED
        bill = session.query(Expense).filter(Expense.expense_id == test_bill_id).first()
        assert bill.status == "SUBMITTED"

        # 2. Attempt to pay before approval -> MUST RAISE UnapprovedBillPaymentException
        with pytest.raises(UnapprovedBillPaymentException) as exc_info:
            service.pay_expense_bill(
                expense_id=test_bill_id,
                payment_date=date(2025, 4, 10),
                payment_mode="NEFT"
            )

        assert "A bill cannot be paid before approval" in str(exc_info.value)

        # Ensure status was not altered
        session.refresh(bill)
        assert bill.status == "SUBMITTED"


def test_separation_of_duties_prevents_self_approval():
    """
    Think for Yourself Requirement:
    Creator and Approver cannot be the same person (Four-Eyes Principle).
    """
    with DatabaseSessionFactory() as session:
        service = ExpenseBillLifecycleService(session)

        test_bill_id = "EXP-TEST-SELF-APPROVE-01"
        existing = session.query(Expense).filter(Expense.expense_id == test_bill_id).first()
        if existing:
            session.delete(existing)
            session.commit()

        service.submit_expense_bill(
            expense_id=test_bill_id,
            vendor_id="V-001",
            expense_date=date(2025, 4, 1),
            due_date=date(2025, 4, 15),
            bill_reference="TEST-REF-8888",
            category_account=5101,
            amount_excl_gst=Decimal("5000.00"),
            gst_rate_percent=Decimal("18.00"),
            submitted_by="EMP-0148",
            description="Team lunch",
            department_id="D09",
        )

        # Same employee tries to approve -> MUST RAISE SeparationOfDutiesViolationException
        with pytest.raises(SeparationOfDutiesViolationException) as exc_info:
            service.approve_expense_bill(
                expense_id=test_bill_id,
                approver_employee_id="EMP-0148"  # Same as submitted_by!
            )

        assert "Separation of Duties" in str(exc_info.value)


def test_happy_path_bill_flow_submitted_to_approved_to_paid():
    """Verify standard legitimate workflow: Submit -> Approved by Manager -> Paid."""
    with DatabaseSessionFactory() as session:
        service = ExpenseBillLifecycleService(session)

        test_bill_id = "EXP-TEST-HAPPY-01"
        existing = session.query(Expense).filter(Expense.expense_id == test_bill_id).first()
        if existing:
            session.delete(existing)
            session.commit()

        # Step 1: Submit by employee EMP-0148
        bill = service.submit_expense_bill(
            expense_id=test_bill_id,
            vendor_id="V-001",
            expense_date=date(2025, 4, 2),
            due_date=date(2025, 4, 16),
            bill_reference="TEST-HAPPY-101",
            category_account=5102,
            amount_excl_gst=Decimal("20000.00"),
            gst_rate_percent=Decimal("18.00"),
            submitted_by="EMP-0148",
            description="Monthly broadband",
            department_id="D09",
        )
        assert bill.status == "SUBMITTED"
        assert str(bill.total_amount) == "23600.00"

        # Step 2: Approve by manager EMP-0121 (different person)
        approved_bill = service.approve_expense_bill(
            expense_id=test_bill_id,
            approver_employee_id="EMP-0121"
        )
        assert approved_bill.status == "APPROVED"
        assert approved_bill.approved_by == "EMP-0121"

        # Step 3: Pay by finance
        paid_bill = service.pay_expense_bill(
            expense_id=test_bill_id,
            payment_date=date(2025, 4, 10),
            payment_mode="NEFT"
        )
        assert paid_bill.status == "PAID"
        assert paid_bill.paid_date == date(2025, 4, 10)
