import sys
import time
from pathlib import Path
from decimal import Decimal
from sqlalchemy import text

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.database import DatabaseSessionFactory, database_engine
from app.models.payroll_run import PayrollRun
from app.services.payroll_run_service import PayrollRunService
from app.services.ledger_service import DoubleEntryLedgerService

def time_18_month_payroll():
    months_list = [
        "2025-04", "2025-05", "2025-06", "2025-07", "2025-08", "2025-09",
        "2025-10", "2025-11", "2025-12", "2026-01", "2026-02", "2026-03",
        "2026-04", "2026-05", "2026-06", "2026-07", "2026-08", "2026-09"
    ]
    start_time = time.perf_counter()
    with DatabaseSessionFactory() as session:
        ledger_service = DoubleEntryLedgerService()
        payroll_service = PayrollRunService(database_session=session, ledger_service=ledger_service)
        for month in months_list:
            run_id = f"PR-{month}"
            existing = session.query(PayrollRun).filter(PayrollRun.run_id == run_id).first()
            if not existing or existing.status in ["DRAFT", "REVERSED"]:
                payroll_service.process_payroll_run(payroll_month=month, run_by="BENCHMARK")
    total_duration = time.perf_counter() - start_time
    return total_duration

def run_and_time_query(query_sql, params=None, iterations=5):
    timings = []
    with DatabaseSessionFactory() as session:
        for _ in range(iterations):
            t0 = time.perf_counter()
            session.execute(text(query_sql), params or {}).fetchall()
            timings.append((time.perf_counter() - t0) * 1000)
    avg_ms = sum(timings) / len(timings)
    return avg_ms

def get_explain_plan(query_sql, params=None):
    is_sqlite = str(database_engine.url).startswith("sqlite")
    prefix = "EXPLAIN QUERY PLAN " if is_sqlite else "EXPLAIN "
    with DatabaseSessionFactory() as session:
        result = session.execute(text(prefix + query_sql), params or {}).fetchall()
        lines = [str(row[0] if len(row) == 1 else " | ".join(str(c) for c in row)) for row in result]
        return "\n".join(lines)

def run_profiling():
    print("=" * 70)
    print("TASK 18: BASELINE PERFORMANCE PROFILING & EXPLAIN")
    print("=" * 70)

    print("Timing 18-month payroll run...")
    payroll_duration = time_18_month_payroll()
    print(f"18-Month Payroll Run Time: {payroll_duration:.3f} seconds\n")

    query_1_sql = "SELECT * FROM attendance WHERE employee_id = :emp_id AND attendance_date >= :dt_start AND attendance_date <= :dt_end"
    query_1_params = {"emp_id": "EMP-0001", "dt_start": "2025-04-01", "dt_end": "2026-09-30"}

    query_2_sql = "SELECT * FROM salary_structures WHERE employee_id = :emp_id AND effective_from <= :effective_dt ORDER BY effective_from DESC"
    query_2_params = {"emp_id": "EMP-0001", "effective_dt": "2026-01-01"}

    query_3_sql = "SELECT i.invoice_id, i.invoice_number, c.client_name, i.total_amount, i.balance_due FROM invoices i JOIN clients c ON i.client_id = c.client_id WHERE i.status = :status AND i.due_date < :due_dt"
    query_3_params = {"status": "SENT", "due_dt": "2026-01-01"}

    q1_time = run_and_time_query(query_1_sql, query_1_params)
    q2_time = run_and_time_query(query_2_sql, query_2_params)
    q3_time = run_and_time_query(query_3_sql, query_3_params)

    print("-" * 70)
    print("SLOWEST 3 QUERIES BASELINE EXECUTION TIME:")
    print("-" * 70)
    print(f"Query 1 (Attendance Range Lookup):       {q1_time:8.3f} ms")
    print(f"Query 2 (Salary Structures Effective):   {q2_time:8.3f} ms")
    print(f"Query 3 (Invoices & Client Join Filter): {q3_time:8.3f} ms")

    print("\n" + "=" * 70)
    print("EXPLAIN QUERY PLANS (BEFORE INDEXES):")
    print("=" * 70)

    print("\n--- Query 1 Plan (Attendance) ---")
    print(get_explain_plan(query_1_sql, query_1_params))

    print("\n--- Query 2 Plan (Salary Structures) ---")
    print(get_explain_plan(query_2_sql, query_2_params))

    print("\n--- Query 3 Plan (Invoices) ---")
    print(get_explain_plan(query_3_sql, query_3_params))
    print("=" * 70)

if __name__ == "__main__":
    run_profiling()
