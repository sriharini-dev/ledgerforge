from pathlib import Path
import sys
from decimal import Decimal
from datetime import datetime
import pandas as pd
from sqlalchemy.orm import Session

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from app.database import DatabaseSessionFactory
from app.models.invoice import Client, Invoice, InvoiceItem, InvoicePayment

CANONICAL_DATA_DIRECTORY = Path(r"D:\growmar\Python Developer-20261020T070723Z-1-001\Python Developer\03_Data\csv")


def load_invoicing_datasets(database_session: Session, source_directory_path: Path = CANONICAL_DATA_DIRECTORY) -> None:
    clients_dataframe = pd.read_csv(source_directory_path / "clients.csv")
    invoices_dataframe = pd.read_csv(source_directory_path / "invoices.csv")
    invoice_items_dataframe = pd.read_csv(source_directory_path / "invoice_items.csv")
    invoice_payments_dataframe = pd.read_csv(source_directory_path / "invoice_payments.csv")

    for _, row in clients_dataframe.iterrows():
        existing_client = database_session.query(Client).filter(Client.client_id == row["client_id"]).first()
        if not existing_client:
            database_session.add(
                Client(
                    client_id=str(row["client_id"]),
                    client_name=str(row["client_name"]),
                    industry=str(row["industry"]) if pd.notna(row["industry"]) else None,
                    city=str(row["city"]) if pd.notna(row["city"]) else None,
                    state_or_region=str(row["state_or_region"]) if pd.notna(row["state_or_region"]) else None,
                    country=str(row["country"]) if pd.notna(row["country"]) else "India",
                    client_type=str(row["client_type"]) if pd.notna(row["client_type"]) else None,
                    gst_registration=str(row["gst_registration"]) if pd.notna(row["gst_registration"]) else None,
                    payment_terms_days=int(row["payment_terms_days"]) if pd.notna(row["payment_terms_days"]) else 30,
                    payment_behaviour=str(row["payment_behaviour"]) if pd.notna(row["payment_behaviour"]) else None,
                    primary_service_line=str(row["primary_service_line"]) if pd.notna(row["primary_service_line"]) else None,
                    contact_email=str(row["contact_email"]) if pd.notna(row["contact_email"]) else None,
                    onboarded_on=datetime.strptime(str(row["onboarded_on"]), "%Y-%m-%d").date() if pd.notna(row["onboarded_on"]) else None,
                    is_active=str(row["is_active"]) if pd.notna(row["is_active"]) else "Y",
                )
            )
    database_session.flush()

    for _, row in invoices_dataframe.iterrows():
        existing_invoice = database_session.query(Invoice).filter(Invoice.invoice_id == row["invoice_id"]).first()
        if not existing_invoice:
            raw_status = str(row["status"]).strip().upper() if pd.notna(row["status"]) and str(row["status"]).strip() else "DRAFT"
            created_at_val = datetime.strptime(str(row["created_at"]), "%Y-%m-%d %H:%M:%S") if pd.notna(row["created_at"]) else datetime.utcnow()

            database_session.add(
                Invoice(
                    invoice_id=str(row["invoice_id"]),
                    invoice_number=str(row["invoice_number"]),
                    client_id=str(row["client_id"]),
                    invoice_date=datetime.strptime(str(row["invoice_date"]), "%Y-%m-%d").date(),
                    due_date=datetime.strptime(str(row["due_date"]), "%Y-%m-%d").date(),
                    service_line_account=int(row["service_line_account"]) if pd.notna(row["service_line_account"]) else 4001,
                    currency=str(row["currency"]) if pd.notna(row["currency"]) else "INR",
                    subtotal=Decimal(str(row["subtotal"])),
                    gst_rate_percent=Decimal(str(row["gst_rate_percent"])),
                    gst_amount=Decimal(str(row["gst_amount"])),
                    total_amount=Decimal(str(row["total_amount"])),
                    amount_paid=Decimal(str(row["amount_paid"])),
                    balance_due=Decimal(str(row["balance_due"])),
                    status=raw_status,
                    last_payment_date=datetime.strptime(str(row["last_payment_date"]), "%Y-%m-%d").date() if pd.notna(row["last_payment_date"]) else None,
                    po_number=str(row["po_number"]) if pd.notna(row["po_number"]) else None,
                    carried_in_from_prior_period=str(row["carried_in_from_prior_period"]) if pd.notna(row["carried_in_from_prior_period"]) else "N",
                    created_by=str(row["created_by"]) if pd.notna(row["created_by"]) else "SYSTEM",
                    created_at=created_at_val,
                    ledger_entry_id=str(row["ledger_entry_id"]) if pd.notna(row["ledger_entry_id"]) else None,
                )
            )
    database_session.flush()

    for _, row in invoice_items_dataframe.iterrows():
        existing_item = database_session.query(InvoiceItem).filter(InvoiceItem.invoice_item_id == row["invoice_item_id"]).first()
        if not existing_item:
            database_session.add(
                InvoiceItem(
                    invoice_item_id=str(row["invoice_item_id"]),
                    invoice_id=str(row["invoice_id"]),
                    line_no=int(row["line_no"]),
                    description=str(row["description"]),
                    quantity=Decimal(str(row["quantity"])),
                    unit_price=Decimal(str(row["unit_price"])),
                    amount=Decimal(str(row["amount"])),
                    revenue_account=int(row["revenue_account"]) if pd.notna(row["revenue_account"]) else 4001,
                )
            )
    database_session.flush()

    for _, row in invoice_payments_dataframe.iterrows():
        existing_payment = database_session.query(InvoicePayment).filter(InvoicePayment.payment_id == row["payment_id"]).first()
        if not existing_payment:
            database_session.add(
                InvoicePayment(
                    payment_id=str(row["payment_id"]),
                    invoice_id=str(row["invoice_id"]),
                    payment_date=datetime.strptime(str(row["payment_date"]), "%Y-%m-%d").date(),
                    amount=Decimal(str(row["amount"])),
                    payment_mode=str(row["payment_mode"]) if pd.notna(row["payment_mode"]) else "BANK_TRANSFER",
                    reference_no=str(row["reference_no"]) if pd.notna(row["reference_no"]) else None,
                    received_by=str(row["received_by"]) if pd.notna(row["received_by"]) else "SYSTEM",
                    ledger_entry_id=str(row["ledger_entry_id"]) if pd.notna(row["ledger_entry_id"]) else None,
                )
            )
    database_session.commit()


if __name__ == "__main__":
    db = DatabaseSessionFactory()
    try:
        load_invoicing_datasets(db)
        print("Invoicing datasets loaded successfully into ledgerforge.db")
    finally:
        db.close()
