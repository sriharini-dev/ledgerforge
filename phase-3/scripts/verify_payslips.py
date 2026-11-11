"""
Script to generate and verify 3 sample payslip PDFs for Task 8
"""
from pathlib import Path
import sys
from decimal import Decimal
import pandas as pd

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from app.services.payslip_service import PayslipService

service = PayslipService()
out_dir = Path("data/output/payslips")
out_dir.mkdir(parents=True, exist_ok=True)

pay_df = pd.read_csv(Path(r"D:\growmar\Python Developer-20261020T070723Z-1-001\Python Developer\03_Data\csv\payroll_items.csv"))

test_targets = [
    ("EMP-0002", "PR-2025-04", "Executive High Earner with Bonus"),
    ("EMP-0011", "PR-2025-04", "Overtime Earner with 0.5 LOP Day"),
    ("EMP-0089", "PR-2025-04", "Contractor (PF Exempt)")
]

print("=" * 80)
print("TASK 8: VERIFYING 3 PAYSLIP PDFS AGAINST OFFICIAL PAYROLL_ITEMS")
print("=" * 80)

for emp_id, run_id, label in test_targets:
    data = service.get_payslip_data(emp_id, run_id)
    pdf_path = out_dir / f"{run_id}_{emp_id}.pdf"
    pdf_bytes = service.generate_pdf(data, output_file_path=pdf_path)

    # Compare with payroll_items.csv
    row = pay_df[(pay_df["employee_id"] == emp_id) & (pay_df["run_id"] == run_id)].iloc[0]
    expected_gross = Decimal(str(row["gross_pay"]))
    expected_deductions = Decimal(str(row["total_deductions"]))
    expected_net = Decimal(str(row["net_pay"]))

    assert data["earnings"]["gross_pay"] == expected_gross, f"Gross mismatch for {emp_id}"
    assert data["deductions"]["total_deductions"] == expected_deductions, f"Deductions mismatch for {emp_id}"
    assert data["net_pay"] == expected_net, f"Net pay mismatch for {emp_id}"

    # Safe print without windows cp1252 crash
    sys.stdout.buffer.write(f"Employee: {emp_id} ({label})\n".encode("utf-8"))
    sys.stdout.buffer.write(f"  - Pay Run:    {run_id}\n".encode("utf-8"))
    sys.stdout.buffer.write(f"  - Gross Pay:  {data['earnings']['formatted']['gross_pay']} (Expected: {expected_gross})\n".encode("utf-8"))
    sys.stdout.buffer.write(f"  - Deductions: {data['deductions']['formatted']['total_deductions']} (Expected: {expected_deductions})\n".encode("utf-8"))
    sys.stdout.buffer.write(f"  - Net Pay:    {data['net_pay_formatted']} (Expected: {expected_net})\n".encode("utf-8"))
    sys.stdout.buffer.write(f"  - PDF Path:   {pdf_path} (Size: {len(pdf_bytes):,} bytes)\n".encode("utf-8"))
    sys.stdout.buffer.write(f"  - Audit:      100% MATCH TO THE PAISA [PASS]\n".encode("utf-8"))
    sys.stdout.buffer.write(f"{'-' * 80}\n".encode("utf-8"))

print("ALL 3 EMPLOYEES MATCH OFFICIAL DATA EXACTLY!")
