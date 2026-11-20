import io
import csv
import pytest
import openpyxl
from fastapi.testclient import TestClient

from app.main import app
from app.core.security import create_access_token, hash_password
from app.database import DatabaseSessionFactory
from app.models.user import User

client = TestClient(app)


@pytest.fixture(scope="module", autouse=True)
def ensure_export_test_users_exist():
    # Tokens below are signed for these user ids; auth rejects ids that are not in the users table with 401.
    with DatabaseSessionFactory() as session:
        for user_id, email, role in [("admin_test", "admin@test.com", "ADMIN"), ("hr_rc", "hr_rc@test.com", "HR"), ("emp_rc", "emp_rc@test.com", "EMPLOYEE")]:
            if not session.query(User).filter(User.user_id == user_id).first():
                session.add(User(user_id=user_id, email=email, hashed_password=hash_password("password123"), role=role, is_active=True))
        session.commit()
    yield


def get_token(role: str = "ADMIN", email: str = "admin@test.com", user_id: str = "admin_test"):
    return create_access_token(data={"sub": user_id, "email": email, "role": role})


@pytest.fixture(scope="module")
def admin_headers():
    token = get_token(role="ADMIN", email="admin@test.com", user_id="admin_test")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="module")
def hr_headers():
    token = get_token(role="HR", email="hr_rc@test.com", user_id="hr_rc")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="module")
def employee_headers():
    token = get_token(role="EMPLOYEE", email="emp_rc@test.com", user_id="emp_rc")
    return {"Authorization": f"Bearer {token}"}


# -----------------------------------------------------------------------------
# AUTH & RBAC TESTS
# -----------------------------------------------------------------------------
def test_export_endpoints_require_authentication():
    for endpoint in ["/api/v1/exports/employees", "/api/v1/exports/payroll", "/api/v1/exports/ledger"]:
        res = client.get(endpoint)
        assert res.status_code == 401, f"Expected 401 for unauthenticated {endpoint}, got {res.status_code}"


def test_export_endpoints_forbidden_for_regular_employee(employee_headers):
    for endpoint in ["/api/v1/exports/employees", "/api/v1/exports/payroll", "/api/v1/exports/ledger"]:
        res = client.get(endpoint, headers=employee_headers)
        assert res.status_code == 403, f"Expected 403 for employee on {endpoint}, got {res.status_code}"


# -----------------------------------------------------------------------------
# EMPLOYEES EXPORT TESTS
# -----------------------------------------------------------------------------
def test_export_employees_csv_streaming(admin_headers):
    res = client.get("/api/v1/exports/employees?format=csv", headers=admin_headers)
    assert res.status_code == 200
    assert "text/csv" in res.headers["content-type"]
    assert "attachment; filename=" in res.headers["content-disposition"]
    assert ".csv" in res.headers["content-disposition"]

    content = res.text
    reader = csv.reader(io.StringIO(content))
    rows = list(reader)
    header = rows[0]
    assert "employee_id" in header
    assert "full_name" in header
    assert "department_id" in header
    # 745 employees + 1 header row = 746 rows
    assert len(rows) == 746


def test_export_employees_csv_with_department_filter(admin_headers):
    res = client.get("/api/v1/exports/employees?format=csv&department_id=D01", headers=admin_headers)
    assert res.status_code == 200
    rows = list(csv.reader(io.StringIO(res.text)))
    assert len(rows) > 1
    # Check that all returned data rows belong to D01
    dept_idx = rows[0].index("department_id")
    for r in rows[1:]:
        assert r[dept_idx] == "D01"


def test_export_employees_excel(admin_headers):
    res = client.get("/api/v1/exports/employees?format=xlsx", headers=admin_headers)
    assert res.status_code == 200
    assert "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" in res.headers["content-type"]
    assert ".xlsx" in res.headers["content-disposition"]

    wb = openpyxl.load_workbook(io.BytesIO(res.content))
    assert "Employees" in wb.sheetnames
    ws = wb["Employees"]
    assert ws.max_row == 746  # 745 employees + 1 header


# -----------------------------------------------------------------------------
# PAYROLL EXPORT TESTS & ROW COUNT VERIFICATION
# -----------------------------------------------------------------------------
def test_export_payroll_csv_streaming_total_official_count(admin_headers):
    """Verifies that all 7,340 official payroll rows are exported cleanly."""
    res = client.get("/api/v1/exports/payroll?format=csv", headers=admin_headers)
    assert res.status_code == 200
    assert "text/csv" in res.headers["content-type"]

    rows = list(csv.reader(io.StringIO(res.text)))
    header = rows[0]
    assert "payroll_item_id" in header
    assert "net_pay" in header
    assert "gross_pay" in header
    # Exactly 7340 items + 1 header = 7341 rows
    assert len(rows) == 7341, f"Expected 7341 rows (1 header + 7340 data rows), got {len(rows)}"


def test_export_payroll_csv_month_filter(admin_headers):
    res = client.get("/api/v1/exports/payroll?format=csv&month=2025-04", headers=admin_headers)
    assert res.status_code == 200
    rows = list(csv.reader(io.StringIO(res.text)))
    assert len(rows) > 1
    period_start_idx = rows[0].index("period_start")
    for r in rows[1:]:
        assert r[period_start_idx].startswith("2025-04")


def test_export_payroll_excel(admin_headers):
    res = client.get("/api/v1/exports/payroll?format=xlsx&month=2025-04", headers=admin_headers)
    assert res.status_code == 200
    wb = openpyxl.load_workbook(io.BytesIO(res.content))
    assert "Payroll" in wb.sheetnames
    ws = wb["Payroll"]
    assert ws.max_row > 1


# -----------------------------------------------------------------------------
# LEDGER EXPORT TESTS
# -----------------------------------------------------------------------------
def test_export_ledger_csv_streaming(admin_headers):
    res = client.get("/api/v1/exports/ledger?format=csv", headers=admin_headers)
    assert res.status_code == 200
    assert "text/csv" in res.headers["content-type"]

    rows = list(csv.reader(io.StringIO(res.text)))
    header = rows[0]
    assert "entry_id" in header
    assert "account_code" in header
    assert "debit" in header
    assert "credit" in header
    assert len(rows) == 6785  # 6784 lines + 1 header


def test_export_ledger_account_filter(admin_headers):
    res = client.get("/api/v1/exports/ledger?format=csv&account_code=1100", headers=admin_headers)
    assert res.status_code == 200
    rows = list(csv.reader(io.StringIO(res.text)))
    assert len(rows) > 1
    acc_idx = rows[0].index("account_code")
    for r in rows[1:]:
        assert r[acc_idx] == "1100"


def test_export_ledger_excel(admin_headers):
    res = client.get("/api/v1/exports/ledger?format=xlsx&account_code=1100", headers=admin_headers)
    assert res.status_code == 200
    wb = openpyxl.load_workbook(io.BytesIO(res.content))
    assert "General_Ledger" in wb.sheetnames
    ws = wb["General_Ledger"]
    assert ws.max_row > 1
