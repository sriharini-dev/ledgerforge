from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from app.database import DatabaseSessionFactory
from app.services.receivables_service import AccountsReceivableReportService

db = DatabaseSessionFactory()
rep = AccountsReceivableReportService(db)
clients = rep.generate_client_receivables_summary_list()

print("=" * 85)
print("ACCOUNTS RECEIVABLE REPORT (WHO OWES WHAT)")
print("=" * 85)
print(f"{'Client ID':<12} | {'Client Name':<32} | {'Open Invoices':<14} | {'Outstanding Balance (INR)':>20}")
print("-" * 85)
for c in clients[:5]:
    print(f"{c['client_id']:<12} | {c['client_name']:<32} | {c['open_invoice_count']:<14} | {c['total_outstanding_balance']:>20,.2f}")
print("-" * 85)
total_outstanding = sum(c['total_outstanding_balance'] for c in clients)
print(f"{'TOTAL OUTSTANDING (ALL CLIENTS)':<62} | {total_outstanding:>20,.2f}")
print("=" * 85)
db.close()
