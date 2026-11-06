#!/usr/bin/env python3
"""
Verification script for Profit and Loss (Income Statement).
Verifies that totals match the official figures from verify_ledgerforge.py summary.
"""
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from app.services.financial_report_service import FinancialReportService

OFFICIAL_REVENUE = 1260930052.00
OFFICIAL_EXPENSES = 1036246464.42
OFFICIAL_PROFIT = 224683587.58

def main():
    service = FinancialReportService()
    pnl = service.generate_profit_and_loss()

    print("=" * 65)
    print("PROFIT AND LOSS STATEMENT (INCOME STATEMENT)")
    print("=" * 65)
    print(f"Total Revenue  : Rs. {pnl.total_revenue:,.2f} (Official: Rs. {OFFICIAL_REVENUE:,.2f})")
    print(f"Total Expenses : Rs. {pnl.total_expenses:,.2f} (Official: Rs. {OFFICIAL_EXPENSES:,.2f})")
    print(f"Net Profit     : Rs. {pnl.net_profit:,.2f} (Official: Rs. {OFFICIAL_PROFIT:,.2f})")
    print("-" * 65)

    rev_diff = abs(float(pnl.total_revenue) - OFFICIAL_REVENUE)
    exp_diff = abs(float(pnl.total_expenses) - OFFICIAL_EXPENSES)
    prf_diff = abs(float(pnl.net_profit) - OFFICIAL_PROFIT)

    assert rev_diff < 0.01, f"Revenue mismatch: diff={rev_diff}"
    assert exp_diff < 0.01, f"Expense mismatch: diff={exp_diff}"
    assert prf_diff < 0.01, f"Profit mismatch: diff={prf_diff}"

    print(f"PASS: All P&L figures equal official figures within 1 paisa variance!")
    print(f"Revenue breakdown lines : {len(pnl.revenue_items)}")
    print(f"Expense breakdown lines : {len(pnl.expense_items)}")
    print("=" * 65)

if __name__ == "__main__":
    main()
