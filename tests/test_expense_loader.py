"""
Tests for Vendor and Expense Data Ingestion (Task 11 Phase 2).
Verifies exact match between raw CSV row counts and database entities.
"""

import pytest
from sqlalchemy import select, func
from app.database import DatabaseSessionFactory
from app.models.vendor import Vendor
from app.models.expense import Expense
from scripts.load_expense_data import load_vendor_and_expense_datasets


def test_vendor_and_expense_loader_row_counts():
    """Ensure all 30 vendors and 501 expenses from CSV files exist in the database."""
    with DatabaseSessionFactory() as session:
        # Run loader (idempotent)
        results = load_vendor_and_expense_datasets(session, verbose=False)

        vendor_count = session.scalar(select(func.count()).select_from(Vendor))
        expense_count = session.scalar(select(func.count()).select_from(Expense))

        assert vendor_count == 30, f"Expected 30 vendors, got {vendor_count}"
        assert expense_count == 501, f"Expected 501 expenses, got {expense_count}"
        assert results["vendors_matched"] is True
        assert results["expenses_matched"] is True


def test_sample_expense_fields_integrity():
    """Verify specific fields on sample expense EXP-00001."""
    with DatabaseSessionFactory() as session:
        sample = session.query(Expense).filter(Expense.expense_id == "EXP-00001").first()
        assert sample is not None
        assert sample.vendor_id == "V-002"
        assert sample.bill_reference == "BILL-2504-9791"
        assert sample.category_account == 5101
        assert str(sample.total_amount) == "83367.00"
        assert sample.status == "PAID"
