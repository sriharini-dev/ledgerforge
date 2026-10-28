"""
Payroll Verification Script (LF-07: The Heart of the Company)
=============================================================
Runs `calculate_employee_month()` across all 7,340 official payroll rows,
outputs `data/output/my_payroll.csv`, and validates with `verify_ledgerforge.py`.
"""

import sys
import os
from pathlib import Path
from decimal import Decimal
import pandas as pd

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from app.services.payroll_engine import (
    calculate_employee_month,
    FixedSalaryStructure,
    MonthlyAttendanceInput,
    VariablePayInput,
)

DATA_CSV_DIR = Path(r"D:\growmar\Python Developer-20261020T070723Z-1-001\Python Developer\03_Data\csv")
OUTPUT_DIR = PROJECT_ROOT / "data" / "output"
OUTPUT_FILE = OUTPUT_DIR / "my_payroll.csv"


def generate_payroll_output():
    print("Loading reference datasets...")
    pay_df = pd.read_csv(DATA_CSV_DIR / "payroll_items.csv")
    emp_df = pd.read_csv(DATA_CSV_DIR / "employees.csv")
    roles_df = pd.read_csv(DATA_CSV_DIR / "roles.csv")
    struct_df = pd.read_csv(DATA_CSV_DIR / "salary_structures.csv")

    emp_map = emp_df.set_index("employee_id")["employment_type"].to_dict()
    role_level_map = roles_df.set_index("role_id")["level"].to_dict()

    struct_lookup = {}
    for emp_id, group in struct_df.groupby("employee_id"):
        struct_lookup[emp_id] = group

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    results = []
    print(f"Executing Payroll Engine across {len(pay_df):,} rows...")

    for _, r in pay_df.iterrows():
        emp_id = r["employee_id"]
        p_start = r["period_start"]
        p_end = r["period_end"]

        # Resolve active salary structure in the pay period
        emp_structs = struct_lookup.get(emp_id)
        if emp_structs is not None:
            active = emp_structs[
                (emp_structs["effective_from"] <= p_end)
                & ((emp_structs["effective_to"] >= p_start) | emp_structs["effective_to"].isna())
            ]
            comp_map = active.set_index("component_id")["monthly_amount"].to_dict()
        else:
            comp_map = {}

        structure = FixedSalaryStructure(
            monthly_fixed_gross=Decimal(str(r["monthly_fixed_gross"])),
            basic=Decimal(str(comp_map.get("BASIC", 0))),
            hra=Decimal(str(comp_map.get("HRA", 0))),
            conveyance=Decimal(str(comp_map.get("CONV", 0))),
            medical=Decimal(str(comp_map.get("MED", 0))),
            special_allowance=Decimal(str(comp_map.get("SPECIAL", 0))),
        )

        attendance = MonthlyAttendanceInput(
            calendar_days=int(r["calendar_days"]),
            days_employed=int(r["days_employed"]),
            lop_days=Decimal(str(r["lop_days"])),
            payable_days=Decimal(str(r["payable_days"])),
            overtime_hours=Decimal(str(r["overtime_hours_paid"])),
            is_overtime_eligible=True,
        )

        var_pay = VariablePayInput(
            amount=Decimal(str(r["variable_pay"])) if pd.notna(r["variable_pay"]) else Decimal("0.00"),
            pay_type=str(r["variable_pay_type"]) if pd.notna(r["variable_pay_type"]) else None,
        )

        res = calculate_employee_month(
            employee_id=emp_id,
            department_id=r["department_id"],
            role_id=r["role_id"],
            employment_type=emp_map.get(emp_id, "Permanent"),
            level=role_level_map.get(r["role_id"], 1),
            structure=structure,
            attendance=attendance,
            variable_pay=var_pay,
            other_deductions=Decimal(str(r["other_deductions"])) if pd.notna(r["other_deductions"]) else Decimal("0.00"),
        )

        results.append({
            "run_id": r["run_id"],
            "employee_id": emp_id,
            "gross_pay": float(res.gross_pay),
            "total_deductions": float(res.total_deductions),
            "net_pay": float(res.net_pay),
        })

    out_df = pd.DataFrame(results)
    out_df.to_csv(OUTPUT_FILE, index=False)
    print(f"Generated {len(out_df):,} rows -> {OUTPUT_FILE}")


if __name__ == "__main__":
    generate_payroll_output()
