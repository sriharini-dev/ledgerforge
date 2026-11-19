import csv
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Dict, Any
from sqlalchemy import select, func

from app.database import DatabaseSessionFactory
from app.models.invoice import Client, Invoice, InvoiceItem, InvoicePayment
from app.models.vendor import Vendor
from app.models.expense import Expense

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
CSV_DIR = PROJECT_ROOT / "data" / "csv"
if not CSV_DIR.exists():
    CSV_DIR = Path("data/csv").resolve()
if not CSV_DIR.exists():
    CSV_DIR = Path("/app/data/csv").resolve()

def parse_date(val):
    if not val:
        return None
    s = str(val).strip()
    if not s or s.lower() in ("nan", "none", "nat", ""):
        return None
    try:
        return date.fromisoformat(s.split(" ")[0])
    except Exception:
        return None

def parse_datetime(val):
    if not val:
        return datetime.utcnow()
    s = str(val).strip()
    if not s or s.lower() in ("nan", "none", "nat", ""):
        return datetime.utcnow()
    try:
        return datetime.fromisoformat(s)
    except Exception:
        return datetime.utcnow()

def parse_decimal(val):
    if not val:
        return Decimal("0.00")
    s = str(val).strip()
    if not s or s.lower() in ("nan", "none", ""):
        return Decimal("0.00")
    try:
        return Decimal(s)
    except Exception:
        return Decimal("0.00")

def parse_int(val, default=0):
    if not val:
        return default
    s = str(val).strip()
    if not s or s.lower() in ("nan", "none", ""):
        return default
    try:
        return int(float(s))
    except Exception:
        return default

def parse_str(val, default=None):
    if not val:
        return default
    s = str(val).strip()
    if not s or s.lower() in ("nan", "none", ""):
        return default
    return s

def seed_all_financials() -> Dict[str, Any]:
    with DatabaseSessionFactory() as session:
        session.query(InvoicePayment).delete()
        session.query(InvoiceItem).delete()
        session.query(Invoice).delete()
        session.query(Client).delete()
        session.query(Expense).delete()
        session.query(Vendor).delete()
        session.commit()

        clients_to_insert = []
        with open(CSV_DIR / "clients.csv", mode="r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for r in reader:
                clients_to_insert.append({
                    "client_id": parse_str(r.get("client_id")),
                    "client_name": parse_str(r.get("client_name")),
                    "industry": parse_str(r.get("industry")),
                    "city": parse_str(r.get("city")),
                    "state_or_region": parse_str(r.get("state_or_region")),
                    "country": parse_str(r.get("country"), "India"),
                    "client_type": parse_str(r.get("client_type")),
                    "gst_registration": parse_str(r.get("gst_registration")),
                    "payment_terms_days": parse_int(r.get("payment_terms_days"), 30),
                    "payment_behaviour": parse_str(r.get("payment_behaviour")),
                    "primary_service_line": parse_str(r.get("primary_service_line")),
                    "contact_email": parse_str(r.get("contact_email")),
                    "onboarded_on": parse_date(r.get("onboarded_on")),
                    "is_active": parse_str(r.get("is_active"), "Y"),
                })
        session.bulk_insert_mappings(Client, clients_to_insert)
        session.commit()

        invoices_to_insert = []
        with open(CSV_DIR / "invoices.csv", mode="r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for r in reader:
                invoices_to_insert.append({
                    "invoice_id": parse_str(r.get("invoice_id")),
                    "invoice_number": parse_str(r.get("invoice_number")),
                    "client_id": parse_str(r.get("client_id")),
                    "invoice_date": parse_date(r.get("invoice_date")),
                    "due_date": parse_date(r.get("due_date")),
                    "service_line_account": parse_int(r.get("service_line_account"), 4001),
                    "currency": parse_str(r.get("currency"), "INR"),
                    "subtotal": parse_decimal(r.get("subtotal")),
                    "gst_rate_percent": parse_decimal(r.get("gst_rate_percent")),
                    "gst_amount": parse_decimal(r.get("gst_amount")),
                    "total_amount": parse_decimal(r.get("total_amount")),
                    "amount_paid": parse_decimal(r.get("amount_paid")),
                    "balance_due": parse_decimal(r.get("balance_due")),
                    "status": parse_str(r.get("status"), "DRAFT"),
                    "last_payment_date": parse_date(r.get("last_payment_date")),
                    "po_number": parse_str(r.get("po_number")),
                    "carried_in_from_prior_period": parse_str(r.get("carried_in_from_prior_period"), "N"),
                    "created_by": parse_str(r.get("created_by"), "SYSTEM"),
                    "created_at": parse_datetime(r.get("created_at")),
                    "ledger_entry_id": parse_str(r.get("ledger_entry_id")),
                })
        session.bulk_insert_mappings(Invoice, invoices_to_insert)
        session.commit()

        items_to_insert = []
        with open(CSV_DIR / "invoice_items.csv", mode="r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for r in reader:
                items_to_insert.append({
                    "invoice_item_id": parse_str(r.get("invoice_item_id")),
                    "invoice_id": parse_str(r.get("invoice_id")),
                    "line_no": parse_int(r.get("line_no"), 1),
                    "description": parse_str(r.get("description"), ""),
                    "quantity": parse_decimal(r.get("quantity")),
                    "unit_price": parse_decimal(r.get("unit_price")),
                    "amount": parse_decimal(r.get("amount")),
                    "revenue_account": parse_int(r.get("revenue_account"), 4001),
                })
        session.bulk_insert_mappings(InvoiceItem, items_to_insert)
        session.commit()

        pmts_to_insert = []
        with open(CSV_DIR / "invoice_payments.csv", mode="r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for r in reader:
                pmts_to_insert.append({
                    "payment_id": parse_str(r.get("payment_id")),
                    "invoice_id": parse_str(r.get("invoice_id")),
                    "payment_date": parse_date(r.get("payment_date")),
                    "amount": parse_decimal(r.get("amount")),
                    "payment_mode": parse_str(r.get("payment_mode"), "BANK_TRANSFER"),
                    "reference_no": parse_str(r.get("reference_no")),
                    "received_by": parse_str(r.get("received_by"), "SYSTEM"),
                    "ledger_entry_id": parse_str(r.get("ledger_entry_id")),
                })
        session.bulk_insert_mappings(InvoicePayment, pmts_to_insert)
        session.commit()

        vendors_to_insert = []
        with open(CSV_DIR / "vendors.csv", mode="r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for r in reader:
                vendors_to_insert.append({
                    "vendor_id": parse_str(r.get("vendor_id")),
                    "vendor_name": parse_str(r.get("vendor_name")),
                    "primary_expense_account": parse_int(r.get("primary_expense_account"), 5101),
                    "payment_terms_days": parse_int(r.get("payment_terms_days"), 30),
                    "city": parse_str(r.get("city")),
                    "gst_registration": parse_str(r.get("gst_registration")),
                    "is_active": parse_str(r.get("is_active"), "Y"),
                })
        session.bulk_insert_mappings(Vendor, vendors_to_insert)
        session.commit()

        expenses_to_insert = []
        with open(CSV_DIR / "expenses.csv", mode="r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for r in reader:
                expenses_to_insert.append({
                    "expense_id": parse_str(r.get("expense_id")),
                    "expense_date": parse_date(r.get("expense_date")),
                    "category_account": parse_int(r.get("category_account"), 5101),
                    "vendor_id": parse_str(r.get("vendor_id")),
                    "bill_reference": parse_str(r.get("bill_reference"), ""),
                    "description": parse_str(r.get("description")),
                    "department_id": parse_str(r.get("department_id")),
                    "amount_excl_gst": parse_decimal(r.get("amount_excl_gst")),
                    "gst_rate_percent": parse_decimal(r.get("gst_rate_percent")),
                    "gst_amount": parse_decimal(r.get("gst_amount")),
                    "total_amount": parse_decimal(r.get("total_amount")),
                    "due_date": parse_date(r.get("due_date")),
                    "paid_date": parse_date(r.get("paid_date")),
                    "status": parse_str(r.get("status"), "SUBMITTED"),
                    "payment_mode": parse_str(r.get("payment_mode")),
                    "submitted_by": parse_str(r.get("submitted_by")),
                    "approved_by": parse_str(r.get("approved_by")),
                    "ledger_entry_id": parse_str(r.get("ledger_entry_id")),
                    "payment_ledger_entry_id": parse_str(r.get("payment_ledger_entry_id")),
                    "created_at": parse_datetime(r.get("created_at")),
                })
        session.bulk_insert_mappings(Expense, expenses_to_insert)
        session.commit()

        counts = {
            "clients": session.scalar(select(func.count()).select_from(Client)),
            "invoices": session.scalar(select(func.count()).select_from(Invoice)),
            "invoice_items": session.scalar(select(func.count()).select_from(InvoiceItem)),
            "invoice_payments": session.scalar(select(func.count()).select_from(InvoicePayment)),
            "vendors": session.scalar(select(func.count()).select_from(Vendor)),
            "expenses": session.scalar(select(func.count()).select_from(Expense)),
        }
        return {"status": "success", "counts": counts}

def seed_all_financials_if_needed() -> Dict[str, Any]:
    try:
        with DatabaseSessionFactory() as session:
            inv_count = session.scalar(select(func.count()).select_from(Invoice))
            if inv_count and inv_count > 0:
                return {"status": "skipped", "invoices": inv_count}
        return seed_all_financials()
    except Exception as e:
        return {"status": "error", "error": str(e)}
