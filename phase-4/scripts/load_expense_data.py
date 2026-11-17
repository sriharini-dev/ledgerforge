"""
Data Loader Script for Vendors and Operational Expense Bills (Task 11).
Ingests vendors.csv and expenses.csv from the canonical dataset into the SQLite/PostgreSQL database.
Provides clean conversion of dates, high-precision Decimals, and status mappings.
"""

from pathlib import Path
import sys
from decimal import Decimal
from datetime import datetime
from typing import Dict, Any, Optional
import pandas as pd
from sqlalchemy.orm import Session

# Add project root to sys.path
PROJECT_ROOT_DIRECTORY = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT_DIRECTORY) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT_DIRECTORY))

from app.database import DatabaseSessionFactory
from app.models.vendor import Vendor
from app.models.expense import Expense

CANONICAL_DATA_DIRECTORY = Path(r"D:\growmar\Python Developer-20261020T070723Z-1-001\Python Developer\03_Data\csv")


def parse_date_safe(date_string: Any) -> Optional[datetime.date]:
    """Safely parse YYYY-MM-DD date strings, handling NaN and empty values."""
    if pd.isna(date_string) or not str(date_string).strip():
        return None
    try:
        return datetime.strptime(str(date_string).strip(), "%Y-%m-%d").date()
    except ValueError:
        return None


def parse_decimal_safe(amount_value: Any) -> Decimal:
    """Safely convert numeric and float values to high-precision Decimal with 2 decimal places."""
    if pd.isna(amount_value) or amount_value is None:
        return Decimal("0.00")
    return Decimal(str(amount_value))


def load_vendor_and_expense_datasets(
    database_session: Session,
    source_directory_path: Path = CANONICAL_DATA_DIRECTORY,
    verbose: bool = True
) -> Dict[str, Any]:
    """
    Ingest vendors and expenses CSV datasets into the database.
    """
    vendors_csv_file_path = source_directory_path / "vendors.csv"
    expenses_csv_file_path = source_directory_path / "expenses.csv"

    if not vendors_csv_file_path.exists():
        raise FileNotFoundError(f"Missing vendors CSV at: {vendors_csv_file_path}")
    if not expenses_csv_file_path.exists():
        raise FileNotFoundError(f"Missing expenses CSV at: {expenses_csv_file_path}")

    vendors_dataframe = pd.read_csv(vendors_csv_file_path)
    expenses_dataframe = pd.read_csv(expenses_csv_file_path)

    # 1. Ingest Vendors
    inserted_vendors_count = 0
    for _, row in vendors_dataframe.iterrows():
        existing_vendor = (
            database_session.query(Vendor)
            .filter(Vendor.vendor_id == str(row["vendor_id"]))
            .first()
        )
        if not existing_vendor:
            vendor_instance = Vendor(
                vendor_id=str(row["vendor_id"]),
                vendor_name=str(row["vendor_name"]),
                primary_expense_account=int(row["primary_expense_account"]) if pd.notna(row["primary_expense_account"]) else 5101,
                payment_terms_days=int(row["payment_terms_days"]) if pd.notna(row["payment_terms_days"]) else 30,
                city=str(row["city"]) if pd.notna(row["city"]) else None,
                gst_registration=str(row["gst_registration"]) if pd.notna(row["gst_registration"]) else None,
                is_active=str(row["is_active"]) if pd.notna(row["is_active"]) else "Y",
            )
            database_session.add(vendor_instance)
            inserted_vendors_count += 1

    database_session.flush()

    # 2. Ingest Expenses
    inserted_expenses_count = 0
    for _, row in expenses_dataframe.iterrows():
        existing_expense = (
            database_session.query(Expense)
            .filter(Expense.expense_id == str(row["expense_id"]))
            .first()
        )
        if not existing_expense:
            raw_status = str(row["status"]).strip().upper() if pd.notna(row["status"]) else "SUBMITTED"
            expense_instance = Expense(
                expense_id=str(row["expense_id"]),
                expense_date=parse_date_safe(row["expense_date"]),
                category_account=int(row["category_account"]) if pd.notna(row["category_account"]) else 5101,
                vendor_id=str(row["vendor_id"]),
                bill_reference=str(row["bill_reference"]),
                description=str(row["description"]) if pd.notna(row["description"]) else None,
                department_id=str(row["department_id"]) if pd.notna(row["department_id"]) else None,
                amount_excl_gst=parse_decimal_safe(row["amount_excl_gst"]),
                gst_rate_percent=parse_decimal_safe(row["gst_rate_percent"]),
                gst_amount=parse_decimal_safe(row["gst_amount"]),
                total_amount=parse_decimal_safe(row["total_amount"]),
                due_date=parse_date_safe(row["due_date"]),
                paid_date=parse_date_safe(row["paid_date"]),
                status=raw_status,
                payment_mode=str(row["payment_mode"]) if pd.notna(row["payment_mode"]) else None,
                submitted_by=str(row["submitted_by"]) if pd.notna(row["submitted_by"]) else None,
                approved_by=str(row["approved_by"]) if pd.notna(row["approved_by"]) else None,
                ledger_entry_id=str(row["ledger_entry_id"]) if pd.notna(row["ledger_entry_id"]) else None,
                payment_ledger_entry_id=str(row["payment_ledger_entry_id"]) if pd.notna(row["payment_ledger_entry_id"]) else None,
            )
            database_session.add(expense_instance)
            inserted_expenses_count += 1

    database_session.commit()

    total_vendors_in_db = database_session.query(Vendor).count()
    total_expenses_in_db = database_session.query(Expense).count()

    if verbose:
        print("\n" + "=" * 65)
        print("VENDOR & EXPENSE DATA LOADER VERIFICATION")
        print("=" * 65)
        print(f"{'Table Name':<25} | {'CSV Count':<10} | {'DB Count':<10} | {'Status'}")
        print("-" * 65)
        v_status = "MATCH [OK]" if len(vendors_dataframe) == total_vendors_in_db else "MISMATCH [FAIL]"
        e_status = "MATCH [OK]" if len(expenses_dataframe) == total_expenses_in_db else "MISMATCH [FAIL]"
        print(f"{'vendors':<25} | {len(vendors_dataframe):<10} | {total_vendors_in_db:<10} | {v_status}")
        print(f"{'expenses':<25} | {len(expenses_dataframe):<10} | {total_expenses_in_db:<10} | {e_status}")
        print("=" * 65)
        print(f"Newly inserted: {inserted_vendors_count} vendors, {inserted_expenses_count} expenses.\n")

    return {
        "vendors_count": total_vendors_in_db,
        "expenses_count": total_expenses_in_db,
        "vendors_matched": len(vendors_dataframe) == total_vendors_in_db,
        "expenses_matched": len(expenses_dataframe) == total_expenses_in_db,
    }


if __name__ == "__main__":
    session = DatabaseSessionFactory()
    try:
        load_vendor_and_expense_datasets(session)
    finally:
        session.close()
