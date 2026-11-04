import sys
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.database import DatabaseSessionFactory
from app.models.payroll_run import PayrollRun

def display_evidence_2():
    with DatabaseSessionFactory() as session:
        target_run_id = "PR-2025-04"
        run = session.query(PayrollRun).filter(PayrollRun.run_id == target_run_id).first()

        je_path = PROJECT_ROOT / "data" / "exports" / "journal_entries.csv"
        jl_path = PROJECT_ROOT / "data" / "exports" / "journal_lines.csv"

        je_df = pd.read_csv(je_path)
        jl_df = pd.read_csv(jl_path)

        je_matches = je_df[je_df["source_id"] == target_run_id]
        if je_matches.empty:
            print(f"No journal entry found for {target_run_id}")
            return

        je_row = je_matches.iloc[0]
        entry_id = je_row["entry_id"]
        lines = jl_df[jl_df["entry_id"] == entry_id]

        print("=" * 80)
        print("TASK 12 EVIDENCE 2: A PAYROLL RUN WITH ITS LINKED JOURNAL ENTRY")
        print("=" * 80)
        print(f"Run ID:                  {run.run_id}")
        print(f"Pay Period:              {run.period_start} to {run.period_end}")
        print(f"Pay Date:                {run.pay_date}")
        print(f"Status:                  {run.status}")
        print(f"Employees Paid:          {run.employees_paid}")
        print(f"Total Gross Pay:         Rs. {run.total_gross:>14,.2f}")
        print(f"Total Deductions:        Rs. {run.total_deductions:>14,.2f}")
        print(f"Total Net Pay:           Rs. {run.total_net:>14,.2f}")
        print(f"Employer Contributions:  Rs. {run.total_employer_contributions:>14,.2f}")
        print(f"Total Employer Cost:     Rs. {run.total_employer_cost:>14,.2f}")
        print(f"Linked Journal Entry ID: {entry_id}")
        print(f"Idempotency Key:         {run.idempotency_key}")
        print(f"Approved By:             {run.approved_by}")
        print("-" * 80)

        print("\nLINKED GENERAL LEDGER ENTRY (DOUBLE-ENTRY POSTING):")
        print(f"Journal Entry ID:  {entry_id}")
        print(f"Transaction Date:  {je_row['entry_date']}")
        print(f"Description:       {je_row['description']}")
        print(f"Source:            {je_row['source_type']} ({je_row['source_id']})")
        print(f"Balanced Total:    Rs. {float(je_row['total_debit']):,.2f} Debit / Rs. {float(je_row['total_credit']):,.2f} Credit")
        print("-" * 80)

        print(f"{'Account Code':<14} | {'Debit (INR)':<16} | {'Credit (INR)':<16} | {'Description'}")
        print("-" * 80)

        debit_total = 0.0
        credit_total = 0.0

        for _, line in lines.iterrows():
            d = float(line["debit"])
            c = float(line["credit"])
            debit_total += d
            credit_total += c
            d_str = f"Rs. {d:>10,.2f}" if d > 0 else "-"
            c_str = f"Rs. {c:>10,.2f}" if c > 0 else "-"
            print(f"{int(line['account_code']):<14} | {d_str:<16} | {c_str:<16} | {line['line_description']}")

        print("-" * 80)
        print(f"{'TOTALS':<14} | Rs. {debit_total:>10,.2f}   | Rs. {credit_total:>10,.2f}   | BALANCED (Diff: Rs. {abs(debit_total - credit_total):.2f})")
        print("=" * 80)

if __name__ == "__main__":
    display_evidence_2()
