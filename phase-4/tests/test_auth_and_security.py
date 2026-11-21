import pytest
from starlette.testclient import TestClient
from datetime import timedelta
from app.main import app
from app.database import DatabaseSessionFactory
from app.models.user import User
from app.core.security import create_access_token

client = TestClient(app)

def get_token_for(email: str, password: str) -> str:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}: {res.text}"
    return res.json()["access_token"]

def test_no_token_returns_401_across_multiple_routes():
    routes_to_test = [
        ("POST", "/api/v1/payroll-runs/2025-04/draft", {}),
        ("POST", "/api/v1/payroll-runs/2025-04/process", {}),
        ("POST", "/api/v1/payroll-runs/2025-04/approve-and-post", {}),
        ("POST", "/api/v1/payroll-runs/2025-04/reverse", {"reversal_reason": "test", "operator_id": "test"}),
        ("POST", "/api/v1/expenses/submit", {
            "expense_id": "EXP-SEC-01",
            "vendor_id": "V-001",
            "expense_date": "2025-04-01",
            "due_date": "2025-04-10",
            "bill_reference": "BILL-SEC-01",
            "category_account": 5101,
            "amount_excl_gst": 1000.0,
            "gst_rate_percent": 18.0,
            "submitted_by": "EMP-0011",
            "department_id": "D01",
        }),
        ("POST", "/api/v1/expenses/EXP-SEC-01/approve", {"approver_employee_id": "EMP-0002"}),
        ("GET", "/api/v1/payslips/EMP-0002/PR-2025-04", None),
    ]

    for method, path, payload in routes_to_test:
        if method == "POST":
            response = client.post(path, json=payload)
        else:
            response = client.get(path)
        assert response.status_code == 401, f"Expected 401 for {method} {path}, got {response.status_code}"
        assert "Authentication token required" in response.json()["detail"] or "detail" in response.json()

def test_invalid_or_expired_token_returns_401():
    fake_token = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.invalidpayload.signature"
    res = client.post(
        "/api/v1/payroll-runs/2025-04/draft",
        headers={"Authorization": f"Bearer {fake_token}"}
    )
    assert res.status_code == 401
    assert "Invalid or expired token" in res.json()["detail"]

    expired_token = create_access_token(
        data={"sub": "USR-ADMIN-01", "role": "ADMIN"},
        expires_delta=timedelta(minutes=-10)
    )
    res_exp = client.post(
        "/api/v1/payroll-runs/2025-04/draft",
        headers={"Authorization": f"Bearer {expired_token}"}
    )
    assert res_exp.status_code == 401
    assert "Invalid or expired token" in res_exp.json()["detail"]

def test_wrong_role_returns_403_for_at_least_5_routes():
    employee_token = get_token_for("employee1@ledgerforge.io", "EmployeePassword@123")
    headers = {"Authorization": f"Bearer {employee_token}"}

    protected_admin_hr_routes = [
        ("POST", "/api/v1/payroll-runs/2025-04/draft", {}),
        ("POST", "/api/v1/payroll-runs/2025-04/process", {}),
        ("POST", "/api/v1/payroll-runs/2025-04/approve-and-post", {}),
        ("POST", "/api/v1/payroll-runs/2025-04/reverse", {"reversal_reason": "test", "operator_id": "test"}),
        ("POST", "/api/v1/expenses/EXP-SEC-01/approve", {"approver_employee_id": "EMP-0002"}),
        ("POST", "/api/v1/expenses/EXP-SEC-01/pay", {"payment_date": "2025-04-10", "payment_mode": "NEFT"}),
        ("GET", "/api/v1/payroll-runs/2025-04", None),
    ]

    for method, path, payload in protected_admin_hr_routes:
        if method == "POST":
            response = client.post(path, json=payload, headers=headers)
        else:
            response = client.get(path, headers=headers)
        assert response.status_code == 403, f"Expected 403 for {method} {path}, got {response.status_code}: {response.text}"
        assert "Access forbidden" in response.json()["detail"]

def test_hr_cannot_reverse_payroll_run_admin_only():
    hr_token = get_token_for("hr@ledgerforge.io", "HrPassword@123")
    headers = {"Authorization": f"Bearer {hr_token}"}

    res = client.post(
        "/api/v1/payroll-runs/2025-04/reverse",
        json={"reversal_reason": "audit", "operator_id": "EMP-0002"},
        headers=headers
    )
    assert res.status_code == 403
    assert "Access forbidden" in res.json()["detail"]

def test_employee_cannot_read_another_employee_payslip():
    emp1_token = get_token_for("employee1@ledgerforge.io", "EmployeePassword@123")
    headers = {"Authorization": f"Bearer {emp1_token}"}

    res = client.get("/api/v1/payslips/EMP-0012/PR-2025-04?format=json", headers=headers)
    assert res.status_code == 403
    assert "Access forbidden" in res.json()["detail"]
    assert "cannot view payslip" in res.json()["detail"]

def test_employee_can_read_their_own_payslip():
    emp1_token = get_token_for("employee1@ledgerforge.io", "EmployeePassword@123")
    headers = {"Authorization": f"Bearer {emp1_token}"}

    res = client.get("/api/v1/payslips/EMP-0011/PR-2025-04?format=json", headers=headers)
    assert res.status_code == 200
    assert res.json()["employee"]["employee_id"] == "EMP-0011"

def test_deactivated_user_holding_valid_token_is_rejected_with_401():
    with DatabaseSessionFactory() as session:
        user = session.query(User).filter(User.user_id == "USR-DEACT-TEST").first()
        if not user:
            user = User(
                user_id="USR-DEACT-TEST",
                email="deact_test@ledgerforge.io",
                hashed_password="some_valid_hash",
                role="EMPLOYEE",
                employee_id="EMP-0011",
                is_active=True,
            )
            session.add(user)
            session.commit()
        else:
            user.is_active = True
            session.commit()

    valid_token = create_access_token(data={"sub": "USR-DEACT-TEST", "role": "EMPLOYEE"})

    with DatabaseSessionFactory() as session:
        user = session.query(User).filter(User.user_id == "USR-DEACT-TEST").first()
        user.is_active = False
        session.commit()

    headers = {"Authorization": f"Bearer {valid_token}"}
    res = client.get("/api/v1/payslips/EMP-0011/PR-2025-04?format=json", headers=headers)

    assert res.status_code == 401
    assert "Account is deactivated" in res.json()["detail"]