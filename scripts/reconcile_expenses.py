"""
CLI Verification Tool: Reconcile Expenses Dataset with Database (Task 11).
Generates the Evidence Monthly Comparison Table and checks for exact 0.00 difference.
"""

from pathlib import Path
import sys

PROJECT_ROOT_DIRECTORY = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT_DIRECTORY) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT_DIRECTORY))

from app.database import DatabaseSessionFactory
from app.services.spend_report_service import SpendReportService


def run_expense_reconciliation():
    with DatabaseSessionFactory() as session:
        service = SpendReportService(session)
        result = service.reconcile_monthly_totals_with_csv()

        print("\n" + "=" * 90)
        print("TASK 11 EVIDENCE: MONTHLY EXPENSE TOTALS RECONCILIATION TABLE")
        print("=" * 90)
        print(f"{'Month':<10} | {'CSV Rows':<8} | {'DB Rows':<8} | {'CSV Total (INR)':<18} | {'DB Total (INR)':<18} | {'Diff':<8} | {'Status'}")
        print("-" * 90)

        for row in result["comparison_table"]:
            print(
                f"{row['month']:<10} | "
                f"{row['csv_count']:<8} | "
                f"{row['db_count']:<8} | "
                f"Rs.{row['csv_total']:>14,.2f} | "
                f"Rs.{row['db_total']:>14,.2f} | "
                f"{row['difference']:>6.2f} | "
                f"{row['status']}"
            )

        print("=" * 90)
        if result["all_matched"]:
            print(f"[SUCCESS] All {result['months_analyzed']} months match the canonical expenses.csv with 0.00 difference!\n")
        else:
            print("[FAILURE] Detected monthly discrepancy between database and CSV source!\n")


if __name__ == "__main__":
    run_expense_reconciliation()
