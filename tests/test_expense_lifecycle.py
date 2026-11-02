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
    UnauthorizedApproverRoleException,
    InvalidExpenseStatusTransitionError,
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


@pytest.fixture
def lifecycle_service():
    with DatabaseSessionFactory() as session:
        yield ExpenseBillLifecycleService(session)


def test_bill_cannot_be_paid_before_approval(lifecycle_service):
    with DatabaseSessionFactory() as session:
        service = ExpenseBillLifecycleService(session)

        test_bill_id = "EXP-TEST-UNAPPROVED-01"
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

        bill = session.query(Expense).filter(Expense.expense_id == test_bill_id).first()
        assert bill.status == "SUBMITTED"

        with pytest.raises(UnapprovedBillPaymentException) as exc_info:
            service.pay_expense_bill(
                expense_id=test_bill_id,
                payment_date=date(2025, 4, 10),
                payment_mode="NEFT"
            )

        assert "A bill cannot be paid before approval" in str(exc_info.value)

        session.refresh(bill)
        assert bill.status == "SUBMITTED"


def test_separation_of_duties_prevents_self_approval():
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

        with pytest.raises(SeparationOfDutiesViolationException) as exc_info:
            service.approve_expense_bill(
                expense_id=test_bill_id,
                approver_employee_id="EMP-0148"
            )

        assert "Separation of Duties" in str(exc_info.value)


def test_non_manager_cannot_approve_bill():
    with DatabaseSessionFactory() as session:
        service = ExpenseBillLifecycleService(session)

        test_bill_id = "EXP-TEST-NON-MGR-01"
        existing = session.query(Expense).filter(Expense.expense_id == test_bill_id).first()
        if existing:
            session.delete(existing)
            session.commit()

        service.submit_expense_bill(
            expense_id=test_bill_id,
            vendor_id="V-001",
            expense_date=date(2025, 4, 1),
            due_date=date(2025, 4, 15),
            bill_reference="TEST-REF-NONMGR",
            category_account=5101,
            amount_excl_gst=Decimal("5000.00"),
            gst_rate_percent=Decimal("18.00"),
            submitted_by="EMP-0148",
            description="Team equipment",
            department_id="D09",
        )

        with pytest.raises(UnauthorizedApproverRoleException) as exc_info:
            service.approve_expense_bill(
                expense_id=test_bill_id,
                approver_employee_id="EMP-0016"
            )

        assert "Unauthorized Approver" in str(exc_info.value)


def test_happy_path_bill_flow_submitted_to_approved_to_paid():
    with DatabaseSessionFactory() as session:
        service = ExpenseBillLifecycleService(session)

        test_bill_id = "EXP-TEST-HAPPY-01"
        existing = session.query(Expense).filter(Expense.expense_id == test_bill_id).first()
        if existing:
            session.delete(existing)
            session.commit()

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

        approved_bill = service.approve_expense_bill(
            expense_id=test_bill_id,
            approver_employee_id="EMP-0121"
        )
        assert approved_bill.status == "APPROVED"
        assert approved_bill.approved_by == "EMP-0121"

        paid_bill = service.pay_expense_bill(
            expense_id=test_bill_id,
            payment_date=date(2025, 4, 10),
            payment_mode="NEFT"
        )
        assert paid_bill.status == "PAID"
        assert paid_bill.paid_date == date(2025, 4, 10)
