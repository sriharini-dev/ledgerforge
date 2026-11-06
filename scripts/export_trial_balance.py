#!/usr/bin/env python3
"""
Script to generate and export the Trial Balance CSV and verify against official checks.
"""
import sys
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from app.services.financial_report_service import FinancialReportService

def main():
    service = FinancialReportService()
    export_path = Path("data/exports/trial_balance.csv")
    service.export_trial_balance_csv(export_path)
    print(f"Trial balance successfully exported to {export_path}")

    tb_report = service.generate_trial_balance()
    print("=" * 60)
    print("TRIAL BALANCE SUMMARY")
    print("=" * 60)
    print(f"Accounts Count : {tb_report.accounts_count}")
    print(f"Total Debits   : Rs. {tb_report.total_debit:,.2f}")
    print(f"Total Credits  : Rs. {tb_report.total_credit:,.2f}")
    print(f"Difference     : Rs. {tb_report.difference:,.2f}")
    print(f"Is Balanced    : {tb_report.is_balanced}")
    print("=" * 60)

if __name__ == "__main__":
    main()
