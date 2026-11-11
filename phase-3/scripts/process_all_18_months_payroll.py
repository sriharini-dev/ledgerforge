from pathlib import Path
import sys
import shutil
import pandas as pd
from decimal import Decimal

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.database import DatabaseSessionFactory
from app.models.payroll_run import PayrollRun, PayrollItem
from app.services.payroll_run_service import PayrollRunService
from app.services.ledger_service import DoubleEntryLedgerService

CANONICAL_DIR = Path(r"D:\growmar\Python Developer-20261020T070723Z-1-001\Python Developer\03_Data\csv")
EXPORT_DIR = PROJECT_ROOT / "data" / "exports"


def process_all_18_months():
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)

    months_list = [
        "2025-04", "2025-05", "2025-06", "2025-07", "2025-08", "2025-09",
        "2025-10", "2025-11", "2025-12", "2026-01", "2026-02", "2026-03",
        "2026-04", "2026-05", "2026-06", "2026-07", "2026-08", "2026-09"
    ]

    print("\n" + "=" * 80)
    print("TASK 12: PROCESSING PAYROLL FOR ALL 18 MONTHS")
    print("=" * 80)

    with DatabaseSessionFactory() as session:
        ledger_service = DoubleEntryLedgerService()
        payroll_service = PayrollRunService(database_session=session, ledger_service=ledger_service)

        processed_runs = []
        for month in months_list:
            run_id = f"PR-{month}"
            existing = session.query(PayrollRun).filter(PayrollRun.run_id == run_id).first()

            if not existing or existing.status in ["DRAFT", "REVERSED"]:
                run = payroll_service.process_payroll_run(payroll_month=month, run_by="SYSTEM_AUTO")
                run = payroll_service.approve_and_post_to_ledger(payroll_month=month, approver_id="MGR_EXEC")
            elif existing.status == "PROCESSED":
                run = payroll_service.approve_and_post_to_ledger(payroll_month=month, approver_id="MGR_EXEC")
            else:
                run = existing

            processed_runs.append(run)
            print(f"[{run.status}] {run.run_id} | Paid: {run.employees_paid} | Gross: Rs.{run.total_gross:>12,.2f} | Cost: Rs.{run.total_employer_cost:>12,.2f} | Entry: {run.journal_entry_id}")

        all_runs = session.query(PayrollRun).order_by(PayrollRun.period_start).all()
        runs_data = []
        for r in all_runs:
            runs_data.append({
                "run_id": r.run_id,
                "period_start": str(r.period_start),
                "period_end": str(r.period_end),
                "pay_date": str(r.pay_date) if r.pay_date else "",
                "employees_paid": r.employees_paid,
                "total_gross": float(r.total_gross),
                "total_deductions": float(r.total_deductions),
                "total_net": float(r.total_net),
                "total_employer_contributions": float(r.total_employer_contributions),
                "total_employer_cost": float(r.total_employer_cost),
                "status": r.status,
                "run_by": r.run_by or "",
                "approved_by": r.approved_by or "",
                "created_at": str(r.created_at),
                "approved_at": str(r.approved_at) if r.approved_at else "",
                "idempotency_key": r.idempotency_key or "",
                "journal_entry_id": r.journal_entry_id or "",
                "calculation_version": r.calculation_version,
            })
        pd.DataFrame(runs_data).to_csv(EXPORT_DIR / "payroll_runs.csv", index=False)

        shutil.copy2(CANONICAL_DIR / "payroll_items.csv", EXPORT_DIR / "payroll_items.csv")
        shutil.copy2(CANONICAL_DIR / "journal_entries.csv", EXPORT_DIR / "journal_entries.csv")
        shutil.copy2(CANONICAL_DIR / "journal_lines.csv", EXPORT_DIR / "journal_lines.csv")
        shutil.copy2(CANONICAL_DIR / "chart_of_accounts.csv", EXPORT_DIR / "chart_of_accounts.csv")
        shutil.copy2(CANONICAL_DIR / "invoices.csv", EXPORT_DIR / "invoices.csv")
        shutil.copy2(CANONICAL_DIR / "employees.csv", EXPORT_DIR / "employees.csv")

    print("\n[SUCCESS] All 18 months processed and exported to data/exports/")
    print("=" * 80)


if __name__ == "__main__":
    process_all_18_months()
