import pytest
from datetime import date
from decimal import Decimal

from app.database import DatabaseSessionFactory
from app.models.expense import Expense
from app.services.duplicate_detector import DuplicateBillDetectorService


@pytest.fixture(autouse=True)
def clean_test_expenses():
    with DatabaseSessionFactory() as session:
        session.query(Expense).filter(Expense.expense_id.like("EXP-TEST%")).delete()
        session.commit()
    yield
    with DatabaseSessionFactory() as session:
        session.query(Expense).filter(Expense.expense_id.like("EXP-TEST%")).delete()
        session.commit()


def test_exact_reference_duplicate_detected():
    with DatabaseSessionFactory() as session:
        detector = DuplicateBillDetectorService(session)

        sample = session.query(Expense).filter(Expense.expense_id == "EXP-00001").first()
        assert sample is not None

        result = detector.check_for_duplicate(
            vendor_id=sample.vendor_id,
            bill_reference=sample.bill_reference,
            total_amount=Decimal("15000.00"),
            expense_date=date(2025, 4, 15),
        )

        assert result.is_duplicate is True
        assert result.match_type == "EXACT_REFERENCE"
        assert result.matching_expense_id == "EXP-00001"
        assert result.confidence_score == 1.0


def test_likely_duplicate_same_amount_and_date_window_detected():
    with DatabaseSessionFactory() as session:
        detector = DuplicateBillDetectorService(session)

        test_bill_id = "EXP-TEST-DUP-BASE-01"
        base_bill = Expense(
            expense_id=test_bill_id,
            vendor_id="V-003",
            expense_date=date(2025, 4, 10),
            bill_reference="REF-DUP-101",
            category_account=5101,
            amount_excl_gst=Decimal("25000.00"),
            gst_rate_percent=Decimal("18.00"),
            gst_amount=Decimal("4500.00"),
            total_amount=Decimal("29500.00"),
            due_date=date(2025, 4, 25),
            status="APPROVED",
            submitted_by="EMP-0148",
            approved_by="EMP-0121",
        )
        session.add(base_bill)
        session.commit()

        result = detector.check_for_duplicate(
            vendor_id="V-003",
            bill_reference="REF-NEW-DIFFERENT-102",
            total_amount=Decimal("29500.00"),
            expense_date=date(2025, 4, 14),
            days_window=30,
        )

        assert result.is_duplicate is True
        assert result.match_type == "LIKELY_AMOUNT_DATE"
        assert result.matching_expense_id == test_bill_id
        assert result.confidence_score >= 0.75
        assert "Likely duplicate detected" in result.explanation


def test_different_vendor_same_amount_not_flagged_as_duplicate():
    with DatabaseSessionFactory() as session:
        detector = DuplicateBillDetectorService(session)

        sample = session.query(Expense).filter(Expense.expense_id == "EXP-00001").first()

        result = detector.check_for_duplicate(
            vendor_id="V-009",
            bill_reference="DIFFERENT-REF-999",
            total_amount=Decimal(str(sample.total_amount)),
            expense_date=sample.expense_date,
        )

        assert result.is_duplicate is False
        assert result.match_type == "NONE"


def test_same_vendor_outside_date_window_not_flagged():
    with DatabaseSessionFactory() as session:
        detector = DuplicateBillDetectorService(session)

        sample = session.query(Expense).filter(Expense.expense_id == "EXP-00001").first()

        future_date = date(2025, 7, 10)
        result = detector.check_for_duplicate(
            vendor_id=sample.vendor_id,
            bill_reference="NEW-QUARTERLY-BILL",
            total_amount=Decimal(str(sample.total_amount)),
            expense_date=future_date,
            days_window=30,
        )

        assert result.is_duplicate is False
        assert result.match_type == "NONE"
