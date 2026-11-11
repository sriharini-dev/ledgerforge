"""
Interactive Payroll Testing Tool for Students & Practice
========================================================
Run this program to test any salary amount, leave days, and overtime!

Usage:
    python scripts/payroll_calculator_test.py
"""

from decimal import Decimal
import sys
from pathlib import Path

# Setup path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.services.payroll_engine import (
    calculate_employee_month,
    FixedSalaryStructure,
    MonthlyAttendanceInput,
    VariablePayInput,
    round_money
)


def run_interactive_test():
    print("\n" + "=" * 55)
    print("   🎓 WELCOME TO LEDGERFORGE PAYROLL TEST CALCULATOR 🎓")
    print("=" * 55)
    
    try:
        # 1. Inputs from User
        print("\n--- [ STEP 1: SALARY INPUTS ] ---")
        salary_str = input("1. Enter Monthly Fixed Salary (e.g. 30000 or 100000): ").strip() or "30000"
        monthly_salary = Decimal(salary_str)
        
        # Standard split: 40% Basic, 20% HRA, 40% Allowance
        basic = round_money(monthly_salary * Decimal("0.40"))
        hra = round_money(monthly_salary * Decimal("0.20"))
        special = monthly_salary - basic - hra
        
        print(f"   -> Basic Pay (40%):   ₹{basic:,.2f}")
        print(f"   -> HRA (20%):         ₹{hra:,.2f}")
        print(f"   -> Allowances:        ₹{special:,.2f}")

        # 2. Attendance Inputs
        print("\n--- [ STEP 2: ATTENDANCE & LEAVE ] ---")
        cal_days = int(input("2. Calendar Days in Month (default 30): ").strip() or "30")
        lop_days_str = input("3. Leave / LOP Days taken (e.g. 0 or 1 or 2.5): ").strip() or "0"
        lop_days = Decimal(lop_days_str)
        payable_days = Decimal(str(cal_days)) - lop_days
        
        ot_hours_str = input("4. Overtime Hours worked (e.g. 0 or 10): ").strip() or "0"
        ot_hours = Decimal(ot_hours_str)
        
        emp_type = input("5. Employment Type (P for Permanent / C for Contract) [default P]: ").strip().upper()
        employment_type = "Fixed-Term Contract" if emp_type == "C" else "Permanent"

        # 3. Calculation via Payroll Engine
        structure = FixedSalaryStructure(
            monthly_fixed_gross=monthly_salary,
            basic=basic,
            hra=hra,
            conveyance=Decimal("0.00"),
            medical=Decimal("0.00"),
            special_allowance=special
        )
        
        attendance = MonthlyAttendanceInput(
            calendar_days=cal_days,
            days_employed=cal_days,
            lop_days=lop_days,
            payable_days=payable_days,
            overtime_hours=ot_hours,
            is_overtime_eligible=True
        )

        res = calculate_employee_month(
            employee_id="TEST-EMP",
            department_id="D07",  # HR (OT eligible)
            role_id="R038",       # Level 1
            employment_type=employment_type,
            level=1,
            structure=structure,
            attendance=attendance,
            variable_pay=VariablePayInput(amount=Decimal("0.00"))
        )

        # 4. Display Results
        print("\n" + "=" * 55)
        print("          📋 OFFICIAL PAYSLIP BREAKDOWN")
        print("=" * 55)
        print(f" Monthly Fixed Gross:      ₹{res.monthly_fixed_gross:>12,.2f}")
        print(f" Payable Days:              {res.payable_days:>12} / {res.calendar_days} days")
        print(f" Earned Fixed Salary:      ₹{res.earned_fixed_pay:>12,.2f}")
        print(f" Overtime Pay ({res.overtime_hours_paid} hrs):    ₹{res.overtime_pay:>12,.2f}")
        print("-" * 55)
        print(f" 💰 GROSS EARNINGS:         ₹{res.gross_pay:>12,.2f}")
        print("-" * 55)
        print(f" ✂️ DEDUCTIONS:")
        print(f"    - PF (Provident Fund): ₹{res.pf_employee:>12,.2f}  (12% on Basic up to 15k)")
        print(f"    - ESI (Health Ins):    ₹{res.esi_employee:>12,.2f}  (0.75% if gross <= 21k)")
        print(f"    - Professional Tax:    ₹{res.professional_tax:>12,.2f}  (₹200 if gross >= 25k)")
        print(f"    - TDS (Income Tax):    ₹{res.tds:>12,.2f}  (New Tax Regime slabs)")
        print("-" * 55)
        print(f" 🔴 TOTAL DEDUCTIONS:      ₹{res.total_deductions:>12,.2f}")
        print("=" * 55)
        print(f" 🟢 NET TAKE-HOME SALARY:  ₹{res.net_pay:>12,.2f} 🎉")
        print("=" * 55 + "\n")

    except Exception as e:
        print(f"\n❌ Error during calculation: {e}")


if __name__ == "__main__":
    run_interactive_test()
