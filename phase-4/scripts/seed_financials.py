import os
import sys
from pathlib import Path
import pandas as pd
from sqlalchemy import select, func

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from app.database import DatabaseSessionFactory
from app.models.invoice import Client, Invoice, InvoiceItem, InvoicePayment
from app.models.vendor import Vendor
from app.models.expense import Expense

def sanitize_records(records):
    for r in records:
        for k, v in list(r.items()):
            if pd.isna(v) or v in ("NaN", "nan", "None", ""):
                r[k] = None
    return records

def main():
    csv_dir = PROJECT_ROOT / "data" / "csv"

    with DatabaseSessionFactory() as session:
        clients_records = sanitize_records(pd.read_csv(csv_dir / "clients.csv").to_dict(orient="records"))
        session.bulk_insert_mappings(Client, clients_records)
        session.commit()
        print(f"Loaded {len(clients_records)} clients")

        invoices_records = sanitize_records(pd.read_csv(csv_dir / "invoices.csv").to_dict(orient="records"))
        session.bulk_insert_mappings(Invoice, invoices_records)
        session.commit()
        print(f"Loaded {len(invoices_records)} invoices")

        items_records = sanitize_records(pd.read_csv(csv_dir / "invoice_items.csv").to_dict(orient="records"))
        session.bulk_insert_mappings(InvoiceItem, items_records)
        session.commit()
        print(f"Loaded {len(items_records)} invoice items")

        payments_records = sanitize_records(pd.read_csv(csv_dir / "invoice_payments.csv").to_dict(orient="records"))
        session.bulk_insert_mappings(InvoicePayment, payments_records)
        session.commit()
        print(f"Loaded {len(payments_records)} invoice payments")

        vendors_records = sanitize_records(pd.read_csv(csv_dir / "vendors.csv").to_dict(orient="records"))
        session.bulk_insert_mappings(Vendor, vendors_records)
        session.commit()
        print(f"Loaded {len(vendors_records)} vendors")

        expenses_records = sanitize_records(pd.read_csv(csv_dir / "expenses.csv").to_dict(orient="records"))
        session.bulk_insert_mappings(Expense, expenses_records)
        session.commit()
        print(f"Loaded {len(expenses_records)} expenses")

        counts = {
            "clients": session.scalar(select(func.count()).select_from(Client)),
            "invoices": session.scalar(select(func.count()).select_from(Invoice)),
            "invoice_items": session.scalar(select(func.count()).select_from(InvoiceItem)),
            "invoice_payments": session.scalar(select(func.count()).select_from(InvoicePayment)),
            "vendors": session.scalar(select(func.count()).select_from(Vendor)),
            "expenses": session.scalar(select(func.count()).select_from(Expense)),
        }
        print("Final financial counts in database:", counts)

if __name__ == "__main__":
    main()
