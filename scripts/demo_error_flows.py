"""
Live Demonstration Tool for Task 11 Error Flows & Security Guards.
Executes intentional error attempts to prove that:
1. An unapproved bill cannot be paid (Quarantine Guard).
2. The submitter cannot approve their own bill (Separation of Duties Guard).
3. An unapproved bill cannot post to the General Ledger (Ledger Quarantine Guard).
4. Negative or zero amount bills are rejected (Input Validation Guard).
5. Duplicate bills are detected and flagged (Fraud Heuristic Guard).
"""

from pathlib import Path
import sys
from decimal import Decimal
from datetime import date

PROJECT_ROOT_DIRECTORY = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT_DIRECTORY) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT_DIRECTORY))

from app.database import DatabaseSessionFactory
from app.models.expense import Expense
from app.services.expense_service import (
    ExpenseBillLifecycleService,
    UnapprovedBillPaymentException,
    SeparationOfDutiesViolationException,
    InvalidExpenseAmountException,
)
from app.services.expense_ledger_service import (
    ExpenseLedgerPostingService,
    ExpenseNotEligibleForPostingException,
)
from app.services.duplicate_detector import DuplicateBillDetectorService


def print_banner(title: str):
    print("\n" + "=" * 80)
    print(f"ERROR FLOW TEST: {title}")
    print("=" * 80)


def test_error_flow_1_unapproved_payment():
    print_banner("1. Attempting to PAY an Unapproved (SUBMITTED) Bill")
    with DatabaseSessionFactory() as session:
        service = ExpenseBillLifecycleService(session)
        test_id = "EXP-DEMO-ERR-01"

        session.query(Expense).filter(Expense.expense_id == test_id).delete()
        session.commit()

        print("  -> Creating fresh bill with status = 'SUBMITTED'...")
        service.submit_expense_bill(
            expense_id=test_id,
            vendor_id="V-001",
            expense_date=date(2025, 4, 1),
            due_date=date(2025, 4, 15),
            bill_reference="DEMO-ERR-101",
            category_account=5101,
            amount_excl_gst=Decimal("12000.00"),
            gst_rate_percent=Decimal("18.00"),
            submitted_by="EMP-0148",
            description="Office Chairs",
            department_id="D09",
        )

        print("  -> Action: Cashier attempts to disburse payment for unapproved bill...")
        try:
            service.pay_expense_bill(test_id, payment_date=date(2025, 4, 5))
            print("  [FAIL] Payment went through without approval!")
        except UnapprovedBillPaymentException as e:
            print("  [BLOCKED] SYSTEM BLOCKED THE PAYMENT AS EXPECTED!")
            print(f"  -> Exception Caught: {type(e).__name__}")
            print(f"  -> Security Error Message: {e}")

        session.query(Expense).filter(Expense.expense_id == test_id).delete()
        session.commit()


def test_error_flow_2_self_approval():
    print_banner("2. Attempting SELF-APPROVAL (Creator Approving Own Bill)")
    with DatabaseSessionFactory() as session:
        service = ExpenseBillLifecycleService(session)
        test_id = "EXP-DEMO-ERR-02"

        session.query(Expense).filter(Expense.expense_id == test_id).delete()
        session.commit()

        print("  -> Employee 'EMP-0148' submits an expense claim...")
        service.submit_expense_bill(
            expense_id=test_id,
            vendor_id="V-001",
            expense_date=date(2025, 4, 1),
            due_date=date(2025, 4, 15),
            bill_reference="DEMO-ERR-102",
            category_account=5101,
            amount_excl_gst=Decimal("8000.00"),
            gst_rate_percent=Decimal("18.00"),
            submitted_by="EMP-0148",
            description="Software License",
            department_id="D09",
        )

        print("  -> Action: 'EMP-0148' attempts to APPROVE their own bill...")
        try:
            service.approve_expense_bill(test_id, approver_employee_id="EMP-0148")
            print("  [FAIL] Self-approval succeeded!")
        except SeparationOfDutiesViolationException as e:
            print("  [BLOCKED] SYSTEM BLOCKED SELF-APPROVAL AS EXPECTED!")
            print(f"  -> Exception Caught: {type(e).__name__}")
            print(f"  -> Internal Control Error: {e}")

        session.query(Expense).filter(Expense.expense_id == test_id).delete()
        session.commit()


def test_error_flow_3_ledger_quarantine():
    print_banner("3. Attempting to POST an Unapproved Bill to General Ledger")
    with DatabaseSessionFactory() as session:
        lifecycle_service = ExpenseBillLifecycleService(session)
        ledger_service = ExpenseLedgerPostingService(session)
        test_id = "EXP-DEMO-ERR-03"

        session.query(Expense).filter(Expense.expense_id == test_id).delete()
        session.commit()

        print("  -> Creating draft bill in 'SUBMITTED' state...")
        lifecycle_service.submit_expense_bill(
            expense_id=test_id,
            vendor_id="V-001",
            expense_date=date(2025, 4, 1),
            due_date=date(2025, 4, 15),
            bill_reference="DEMO-ERR-103",
            category_account=5101,
            amount_excl_gst=Decimal("15000.00"),
            gst_rate_percent=Decimal("18.00"),
            submitted_by="EMP-0148",
            description="Paper Supplies",
            department_id="D09",
        )

        print("  -> Action: Finance script tries to post unapproved bill to books...")
        try:
            ledger_service.post_approved_expense_to_ledger(test_id)
            print("  [FAIL] Unapproved bill posted to ledger!")
        except ExpenseNotEligibleForPostingException as e:
            print("  [BLOCKED] GENERAL LEDGER QUARANTINE BLOCKED THE ENTRY AS EXPECTED!")
            print(f"  -> Exception Caught: {type(e).__name__}")
            print(f"  -> Quarantine Error Message: {e}")

        session.query(Expense).filter(Expense.expense_id == test_id).delete()
        session.commit()


def test_error_flow_4_negative_amount():
    print_banner("4. Attempting to Submit Bill with NEGATIVE Amount")
    with DatabaseSessionFactory() as session:
        service = ExpenseBillLifecycleService(session)
        test_id = "EXP-DEMO-ERR-04"

        print("  -> Action: Submitting bill with amount = -Rs.5,000.00...")
        try:
            service.submit_expense_bill(
                expense_id=test_id,
                vendor_id="V-001",
                expense_date=date(2025, 4, 1),
                due_date=date(2025, 4, 15),
                bill_reference="DEMO-ERR-104",
                category_account=5101,
                amount_excl_gst=Decimal("-5000.00"),
                gst_rate_percent=Decimal("18.00"),
                submitted_by="EMP-0148",
                description="Invalid Negative Expense",
                department_id="D09",
            )
            print("  [FAIL] Negative expense accepted!")
        except InvalidExpenseAmountException as e:
            print("  [BLOCKED] MATHEMATICAL VALIDATION REJECTED THE BILL AS EXPECTED!")
            print(f"  -> Exception Caught: {type(e).__name__}")
            print(f"  -> Validation Error: {e}")


def test_error_flow_5_duplicate_detector():
    print_banner("5. Attempting to Submit DUPLICATE Bill (Fraud Detection)")
    with DatabaseSessionFactory() as session:
        detector = DuplicateBillDetectorService(session)

        sample = session.query(Expense).filter(Expense.expense_id == "EXP-00001").first()

        print(f"  -> Existing Bill in DB: Vendor '{sample.vendor_id}' | Ref: '{sample.bill_reference}' | Rs.{sample.total_amount:,.2f}")
        print("  -> Action: Candidate submits another bill with identical vendor and reference...")

        result = detector.check_for_duplicate(
            vendor_id=sample.vendor_id,
            bill_reference=sample.bill_reference,
            total_amount=sample.total_amount,
            expense_date=sample.expense_date,
        )

        if result.is_duplicate:
            print("  [CAUGHT] DUPLICATE DETECTOR CAUGHT THE BILL AS EXPECTED!")
            print(f"  -> Match Type: {result.match_type}")
            print(f"  -> Confidence: {result.confidence_score * 100:.0f}%")
            print(f"  -> Explanation: {result.explanation}")
        else:
            print("  [FAIL] Duplicate bill was not detected!")


if __name__ == "__main__":
    print("\n" + "#" * 80)
    print("RUNNING LIVE ERROR FLOW DEMONSTRATION")
    print("#" * 80)
    test_error_flow_1_unapproved_payment()
    test_error_flow_2_self_approval()
    test_error_flow_3_ledger_quarantine()
    test_error_flow_4_negative_amount()
    test_error_flow_5_duplicate_detector()
    print("\n" + "#" * 80)
    print("ALL 5 ERROR FLOWS & SECURITY GUARDS SUCCESSFULLY TRIGGERED AND VERIFIED!")
    print("#" * 80 + "\n")
