"""
Interactive CLI Script to check employee payslip calculations.
Usage:
    python scripts/check_employee_calculation.py
    python scripts/check_employee_calculation.py EMP-0002
"""
import sys
from pathlib import Path
import pandas as pd

if sys.stdout.encoding.lower() != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from app.services.currency_formatter import format_indian_currency

CSV_PATH = Path(r"D:\growmar\Python Developer-20261020T070723Z-1-001\Python Developer\03_Data\csv\payroll_items.csv")

def inspect_employee(employee_id: str, run_id: str = "PR-2025-04"):
    if not CSV_PATH.exists():
        print(f"Dataset not found at {CSV_PATH}")
        return

    df = pd.read_csv(CSV_PATH)
    matches = df[(df["employee_id"] == employee_id) & (df["run_id"] == run_id)]
    if matches.empty:
        print(f"No payroll record found for {employee_id} in {run_id}")
        return

    r = matches.iloc[0]

    # Use ASCII-safe or UTF-8 safe console formatting
    def fmt(val):
        formatted = format_indian_currency(val)
        return formatted

    print("=" * 75)
    print(f"  PAYROLL CALCULATION CHECK: {employee_id} (Pay Run: {run_id})")
    print("=" * 75)
    print(f"  Calendar Days: {r['calendar_days']:<4} | Payable Days: {r['payable_days']:<4} | LOP Days: {r['lop_days']:<4} | OT Hours: {r['overtime_hours_paid']}")
    print("-" * 75)
    print("  1. EARNINGS COMPONENTS:")
    print(f"     * Basic Pay:                  {fmt(r['basic']):>15}")
    print(f"     * House Rent Allowance (HRA): {fmt(r['hra']):>15}")
    print(f"     * Conveyance Allowance:       {fmt(r['conveyance']):>15}")
    print(f"     * Medical Allowance:          {fmt(r['medical']):>15}")
    print(f"     * Special Allowance:          {fmt(r['special_allowance']):>15}")
    print(f"     * Overtime Pay:               {fmt(r['overtime_pay']):>15}")
    print(f"     * Variable / Bonus:           {fmt(r['variable_pay']):>15}")
    print("     " + "-" * 42)
    print(f"     >> TOTAL GROSS EARNINGS:      {fmt(r['gross_pay']):>15}")
    print("-" * 75)
    print("  2. STATUTORY DEDUCTIONS:")
    print(f"     * Provident Fund (PF):        {fmt(r['pf_employee']):>15}")
    print(f"     * ESI (Employee Share):       {fmt(r['esi_employee']):>15}")
    print(f"     * Professional Tax (PT):      {fmt(r['professional_tax']):>15}")
    print(f"     * TDS (Income Tax):           {fmt(r['tds']):>15}")
    print(f"     * Other Deductions:           {fmt(r['other_deductions']):>15}")
    print("     " + "-" * 42)
    print(f"     >> TOTAL DEDUCTIONS:          {fmt(r['total_deductions']):>15}")
    print("=" * 75)
    print(f"  3. NET TAKE-HOME PAY:")
    print(f"     >> FORMULA: Gross Pay ({fmt(r['gross_pay'])}) - Deductions ({fmt(r['total_deductions'])})")
    print(f"     >> FINAL NET PAY:             {fmt(r['net_pay']):>15}")
    print("=" * 75)
    print(f"  PDF File: data/output/payslips/{run_id}_{employee_id}.pdf")
    print("=" * 75)
    print()

def main():
    target_id = sys.argv[1] if len(sys.argv) > 1 else "EMP-0002"
    if target_id == "ALL":
        for emp in ["EMP-0002", "EMP-0011", "EMP-0089"]:
            inspect_employee(emp)
    else:
        inspect_employee(target_id)

if __name__ == "__main__":
    main()
