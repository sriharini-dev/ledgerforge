import os
import sys
import csv

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from app.database import DatabaseSessionFactory
from app.models.invoice import Invoice, Client

def export_receivables_to_csv():
    target_directories = ["exports", os.path.join("data", "exports")]
    for target_dir in target_directories:
        os.makedirs(target_dir, exist_ok=True)
    
    csv_file_paths = [os.path.join(td, "receivables.csv") for td in target_directories]
    
    database_session = DatabaseSessionFactory()
    try:
        query_results = (
            database_session.query(
                Client.client_name,
                Invoice.invoice_number,
                Invoice.invoice_date,
                Invoice.due_date,
                Invoice.total_amount,
                Invoice.amount_paid,
                Invoice.balance_due,
                Invoice.status,
            )
            .join(Client, Invoice.client_id == Client.client_id)
            .filter(Invoice.status.in_(["SENT", "OVERDUE", "PARTIALLY_PAID"]))
            .order_by(Invoice.due_date.asc())
            .all()
        )
        
        for csv_file_path in csv_file_paths:
            with open(csv_file_path, mode="w", newline="", encoding="utf-8") as file_handle:
                writer = csv.writer(file_handle)
                writer.writerow([
                    "client_name",
                    "invoice_number",
                    "invoice_date",
                    "due_date",
                    "total_amount",
                    "amount_paid",
                    "balance_due",
                    "status",
                ])
                for record in query_results:
                    writer.writerow([
                        record.client_name,
                        record.invoice_number,
                        record.invoice_date.strftime("%Y-%m-%d"),
                        record.due_date.strftime("%Y-%m-%d"),
                        f"{record.total_amount:.2f}",
                        f"{record.amount_paid:.2f}",
                        f"{record.balance_due:.2f}",
                        record.status,
                    ])
            print(f"Exported {len(query_results)} records to {csv_file_path}")
    finally:
        database_session.close()

if __name__ == "__main__":
    export_receivables_to_csv()
