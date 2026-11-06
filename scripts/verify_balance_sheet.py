#!/usr/bin/env python3
"""
Verification script for Balance Sheet and Accounting Equation.
Validates: Assets = Liabilities + Equity + Current Profit (Difference == 0.00).
"""
import sys
from pathlib import Path
from decimal import Decimal

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from app.services.financial_report_service import FinancialReportService

def main():
    service = FinancialReportService()
    bs = service.generate_balance_sheet()

    print("=" * 70)
    print("BALANCE SHEET (STATEMENT OF FINANCIAL POSITION)")
    print("=" * 70)
    print(f"Total Assets                 : Rs. {bs.total_assets:,.2f}")
    print(f"Total Liabilities            : Rs. {bs.total_liabilities:,.2f}")
    print(f"Total Equity                 : Rs. {bs.total_equity:,.2f}")
    print(f"Current Period Net Profit    : Rs. {bs.current_period_profit:,.2f}")
    print("-" * 70)
    print(f"Total Liabilities + Equity   : Rs. {bs.total_liabilities_and_equity:,.2f}")
    print(f"Difference (Equation Check)  : Rs. {bs.difference:,.2f}")
    print(f"Is Balanced                  : {bs.is_balanced}")
    print("=" * 70)

    # Detailed assertion
    assert bs.is_balanced, f"Balance sheet does not balance! Diff: {bs.difference}"
    assert abs(bs.difference) == Decimal("0.00"), f"Equation difference expected 0.00, got {bs.difference}"

    print("PASS: Accounting Equation holds true (Assets = Liabilities + Equity + Profit)!")
    print(f"Asset lines: {len(bs.asset_items)}, Liability lines: {len(bs.liability_items)}, Equity lines: {len(bs.equity_items)}")
    print("=" * 70)

if __name__ == "__main__":
    main()
