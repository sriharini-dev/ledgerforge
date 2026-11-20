import pytest
from starlette.testclient import TestClient
from app.main import app
from app.database import DatabaseSessionFactory
from app.models.expense import Expense

client = TestClient(app)

from app.core.security import create_access_token


@pytest.fixture(autouse=True)
def authenticate_client():
    token = create_access_token(data={"sub": "USR-ADMIN-01", "role": "ADMIN"})
    client.headers["Authorization"] = f"Bearer {token}"
    yield
    client.headers.pop("Authorization", None)



@pytest.fixture(autouse=True)
def clean_test_expenses():
    with DatabaseSessionFactory() as session:
        session.query(Expense).filter(Expense.expense_id.like("EXP-API%")).delete()
        session.commit()
    yield
    with DatabaseSessionFactory() as session:
        session.query(Expense).filter(Expense.expense_id.like("EXP-API%")).delete()
        session.commit()


def test_api_submit_and_approve_and_pay_happy_path():
    test_id = "EXP-API-001"

    submit_res = client.post("/api/v1/expenses/submit", json={
        "expense_id": test_id,
        "vendor_id": "V-001",
        "expense_date": "2025-04-01",
        "due_date": "2025-04-15",
        "bill_reference": "BILL-API-01",
        "category_account": 5101,
        "amount_excl_gst": 10000.00,
        "gst_rate_percent": 18.00,
        "submitted_by": "EMP-0148",
        "description": "API Test Expense",
        "department_id": "D09"
    })
    assert submit_res.status_code == 201
    assert submit_res.json()["status"] == "SUBMITTED"

    approve_res = client.post(f"/api/v1/expenses/{test_id}/approve", json={
        "approver_employee_id": "EMP-0121"
    })
    assert approve_res.status_code == 200
    assert approve_res.json()["status"] == "APPROVED"

    pay_res = client.post(f"/api/v1/expenses/{test_id}/pay", json={
        "payment_date": "2025-04-10",
        "payment_mode": "NEFT"
    })
    assert pay_res.status_code == 200
    assert pay_res.json()["status"] == "PAID"


def test_api_error_flow_1_unapproved_payment_returns_400():
    test_id = "EXP-API-ERR-01"

    client.post("/api/v1/expenses/submit", json={
        "expense_id": test_id,
        "vendor_id": "V-001",
        "expense_date": "2025-04-01",
        "due_date": "2025-04-15",
        "bill_reference": "BILL-API-ERR-01",
        "category_account": 5101,
        "amount_excl_gst": 5000.00,
        "gst_rate_percent": 18.00,
        "submitted_by": "EMP-0148",
        "department_id": "D09"
    })

    pay_res = client.post(f"/api/v1/expenses/{test_id}/pay", json={
        "payment_date": "2025-04-05",
        "payment_mode": "NEFT"
    })

    assert pay_res.status_code == 400
    assert "Payment Quarantine Violation" in pay_res.json()["detail"]


def test_api_error_flow_2_self_approval_returns_403_forbidden():
    test_id = "EXP-API-ERR-02"

    client.post("/api/v1/expenses/submit", json={
        "expense_id": test_id,
        "vendor_id": "V-001",
        "expense_date": "2025-04-01",
        "due_date": "2025-04-15",
        "bill_reference": "BILL-API-ERR-02",
        "category_account": 5101,
        "amount_excl_gst": 7000.00,
        "gst_rate_percent": 18.00,
        "submitted_by": "EMP-0148",
        "department_id": "D09"
    })

    approve_res = client.post(f"/api/v1/expenses/{test_id}/approve", json={
        "approver_employee_id": "EMP-0148"
    })

    assert approve_res.status_code == 403
    assert "Separation of Duties Security Violation" in approve_res.json()["detail"]


def test_api_error_flow_3_non_manager_approval_returns_403_forbidden():
    test_id = "EXP-API-ERR-03"

    client.post("/api/v1/expenses/submit", json={
        "expense_id": test_id,
        "vendor_id": "V-001",
        "expense_date": "2025-04-01",
        "due_date": "2025-04-15",
        "bill_reference": "BILL-API-ERR-03",
        "category_account": 5101,
        "amount_excl_gst": 7000.00,
        "gst_rate_percent": 18.00,
        "submitted_by": "EMP-0148",
        "department_id": "D09"
    })

    approve_res = client.post(f"/api/v1/expenses/{test_id}/approve", json={
        "approver_employee_id": "EMP-0016"
    })

    assert approve_res.status_code == 403
    assert "Manager Authorization Required" in approve_res.json()["detail"]


def test_api_error_flow_4_duplicate_bill_returns_409_conflict():
    dup_res = client.post("/api/v1/expenses/check-duplicate", json={
        "vendor_id": "V-002",
        "bill_reference": "BILL-2504-9791",
        "total_amount": 83367.00,
        "expense_date": "2025-04-01"
    })

    assert dup_res.status_code == 409
    assert dup_res.json()["detail"]["is_duplicate"] is True
    assert dup_res.json()["detail"]["match_type"] == "EXACT_REFERENCE"
