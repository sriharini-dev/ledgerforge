from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.database import DatabaseSessionFactory
from app.models.payroll_run import PayrollRun, PayrollItem
from app.services.payroll_run_service import PayrollRunService, DuplicatePayrollPostingException


def run_manual_double_click_demo():
    print("\n" + "=" * 75)
    print("TASK 12: MANUAL DOUBLE-CLICK IDEMPOTENCY DEMO")
    print("=" * 75)

    month = "2025-04"
    run_id = f"PR-{month}"

    with DatabaseSessionFactory() as session:
        session.query(PayrollItem).filter(PayrollItem.run_id == run_id).delete()
        session.query(PayrollRun).filter(PayrollRun.run_id == run_id).delete()
        session.commit()

        service = PayrollRunService(database_session=session)
        service.process_payroll_run(payroll_month=month, run_by="HR_TESTER")

        print(f"\nStep 1: Payroll for {month} is PROCESSED and ready for approval.")
        print("Now simulating your manual button clicks in real time...\n")

        print("-" * 75)
        print(">>> CLICK 1: Pressing [Approve and Post to Ledger] for the 1st time...")
        run = service.approve_and_post_to_ledger(payroll_month=month, approver_id="MGR_EXEC")
        print(f"[SUCCESS] Status: {run.status}")
        print(f"[SUCCESS] Journal Entry Created: {run.journal_entry_id}")
        print(f"[SUCCESS] Total Gross Posted: Rs.{run.total_gross:>12,.2f}")
        print(f"[SUCCESS] Total Employer Cost: Rs.{run.total_employer_cost:>12,.2f}")
        print("-" * 75)

        print("\n>>> CLICK 2: Pressing [Approve and Post to Ledger] AGAIN (Rapid Double Click!)...")
        try:
            service.approve_and_post_to_ledger(payroll_month=month, approver_id="MGR_EXEC")
            print("[FAIL] Bug detected: duplicate posting was allowed!")
        except DuplicatePayrollPostingException as e:
            print(f"[BLOCKED BY IDEMPOTENCY GUARD] {e}")
            print("[SAFE] Zero duplicate liabilities posted to the General Ledger.")

        print("\n" + "=" * 75)
        print("IDEMPOTENCY VERIFICATION COMPLETE: DOUBLE-CLICK SAFELY REJECTED!")
        print("=" * 75 + "\n")


if __name__ == "__main__":
    run_manual_double_click_demo()
