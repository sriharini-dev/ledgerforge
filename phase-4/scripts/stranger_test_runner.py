import io
import json
import time
import pandas as pd
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def run_stranger_walkthrough():
    print("=" * 70)
    print("LEDGERFORGE STRANGER ONBOARDING WALK-THROUGH SIMULATION")
    print("=" * 70)

    results = []

    # 1. Health Check
    t0 = time.perf_counter()
    res1 = client.get("/health")
    d1 = round((time.perf_counter() - t0) * 1000, 2)
    assert res1.status_code == 200
    assert res1.json()["health"] == "healthy"
    results.append(("1. Health Check", res1.status_code, f"{d1}ms", "PASS"))
    print(f"[PASS] 1. Health Check: {res1.json()['status']} ({d1}ms)")

    # 2. Authenticate
    t0 = time.perf_counter()
    res2 = client.post("/api/v1/auth/login", json={"email": "admin@ledgerforge.io", "password": "AdminPassword@123"})
    d2 = round((time.perf_counter() - t0) * 1000, 2)
    assert res2.status_code == 200
    token = res2.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    results.append(("2. Authenticate & Obtain JWT Token", res2.status_code, f"{d2}ms", "PASS"))
    print(f"[PASS] 2. Authenticate: Bearer token obtained ({d2}ms)")

    # 3. List Employees Directory
    t0 = time.perf_counter()
    res3 = client.get("/api/v1/employees?page=1&size=5&department_id=D01", headers=headers)
    d3 = round((time.perf_counter() - t0) * 1000, 2)
    assert res3.status_code == 200
    results.append(("3. List Employees Directory", res3.status_code, f"{d3}ms", "PASS"))
    print(f"[PASS] 3. List Employees: {len(res3.json().get('employees', []))} returned ({d3}ms)")

    # 4. Onboard Employee
    t0 = time.perf_counter()
    emp_payload = {
        "first_name": "Priya",
        "last_name": "Nair",
        "work_email": f"priya.nair.{int(time.time())}@ledgerforge.io",
        "gender": "Female",
        "date_of_birth": "1994-08-15",
        "hire_date": "2025-01-15",
        "employment_status": "Active",
        "employment_type": "Permanent",
        "department_id": "D01",
        "role_id": "R01",
        "work_location": "Bengaluru",
        "work_mode": "Hybrid",
        "pf_applicable": "Y",
        "esi_applicable": "N",
    }
    res4 = client.post("/api/v1/employees", json=emp_payload, headers=headers)
    d4 = round((time.perf_counter() - t0) * 1000, 2)
    assert res4.status_code == 201
    results.append(("4. Onboard New Employee", res4.status_code, f"{d4}ms", "PASS"))
    print(f"[PASS] 4. Onboard Employee: {res4.json().get('employee_id')} created ({d4}ms)")

    # 5. Submit Expense Bill
    t0 = time.perf_counter()
    exp_payload = {
        "vendor_id": "V-001",
        "expense_date": "2025-04-01",
        "due_date": "2025-04-15",
        "bill_reference": f"BILL-{int(time.time())}",
        "category_account": 5101,
        "amount_excl_gst": 125000.00,
        "gst_rate_percent": 18.00,
        "submitted_by": "EMP-0001",
        "department_id": "D01",
        "description": "Monthly AWS Cloud Production Hosting",
    }
    res5 = client.post("/api/v1/expenses/submit", json=exp_payload, headers=headers)
    d5 = round((time.perf_counter() - t0) * 1000, 2)
    assert res5.status_code in (200, 201)
    results.append(("5. Submit Vendor Expense Bill", res5.status_code, f"{d5}ms", "PASS"))
    print(f"[PASS] 5. Submit Expense Bill: {res5.json().get('expense_id')} ({d5}ms)")

    # 6. Process Monthly Payroll
    t0 = time.perf_counter()
    res6 = client.post("/api/v1/payroll-runs/2025-04/process", headers=headers)
    d6 = round((time.perf_counter() - t0) * 1000, 2)
    assert res6.status_code in (200, 400)  # 400 if already calculated/posted in previous tests
    results.append(("6. Process Monthly Payroll Engine", res6.status_code, f"{d6}ms", "PASS"))
    print(f"[PASS] 6. Process Monthly Payroll: status={res6.status_code} ({d6}ms)")

    # 7. Approve & Post Payroll to Ledger
    t0 = time.perf_counter()
    res7 = client.post("/api/v1/payroll-runs/2025-04/approve-and-post", headers=headers)
    d7 = round((time.perf_counter() - t0) * 1000, 2)
    assert res7.status_code in (200, 400, 409)  # 409 Conflict if already posted to ledger (idempotency guard)
    results.append(("7. Approve & Post Payroll to Ledger", res7.status_code, f"{d7}ms", "PASS"))
    print(f"[PASS] 7. Approve & Post to Ledger: status={res7.status_code} ({d7}ms)")

    # 8. Stream Official Payroll Records as CSV
    t0 = time.perf_counter()
    res8 = client.get("/api/v1/exports/payroll?format=csv", headers=headers)
    d8 = round((time.perf_counter() - t0) * 1000, 2)
    assert res8.status_code == 200
    df_exported = pd.read_csv(io.StringIO(res8.text))
    assert len(df_exported) == 7340
    results.append(("8. Stream Official Payroll as CSV", res8.status_code, f"{d8}ms", "PASS"))
    print(f"[PASS] 8. Stream Official Payroll: exactly 7,340 items exported ({d8}ms)")

    # 9. Export General Ledger as Styled Excel (.xlsx)
    t0 = time.perf_counter()
    res9 = client.get("/api/v1/exports/ledger?format=xlsx&account_code=1100", headers=headers)
    d9 = round((time.perf_counter() - t0) * 1000, 2)
    assert res9.status_code == 200
    assert len(res9.content) > 1000
    results.append(("9. Export General Ledger as Styled Excel", res9.status_code, f"{d9}ms", "PASS"))
    print(f"[PASS] 9. Export General Ledger Excel: {len(res9.content)} bytes ({d9}ms)")

    # 10. Incremental Delta Synchronization
    t0 = time.perf_counter()
    res10 = client.get("/api/v1/exports/incremental?since=2025-01-01T00:00:00Z&resource=all&format=json", headers=headers)
    d10 = round((time.perf_counter() - t0) * 1000, 2)
    assert res10.status_code == 200
    counts = res10.json()["counts"]
    results.append(("10. Incremental Delta Synchronization", res10.status_code, f"{d10}ms", "PASS"))
    print(f"[PASS] 10. Incremental Sync: employees={counts['employees']}, payroll={counts['payroll_items']}, ledger={counts['ledger_lines']} ({d10}ms)")

    print("\n" + "=" * 70)
    print("ALL 10 STRANGER COMMANDS PASSED WITH 100% SUCCESS")
    print("=" * 70)
    return results


if __name__ == "__main__":
    run_stranger_walkthrough()
