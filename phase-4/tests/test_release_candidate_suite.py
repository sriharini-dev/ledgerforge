import pytest
from decimal import Decimal
from fastapi.testclient import TestClient
from app.main import app
from app.database import Base, database_engine, DatabaseSessionFactory
from app.models.user import User
from app.core.security import create_access_token, hash_password
from app.services.currency_formatter import format_indian_currency
from app.services.job_service import BackgroundJobService, JOB_STORE

client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_test_users():
    Base.metadata.create_all(bind=database_engine)
    with DatabaseSessionFactory() as session:
        users_to_create = [
            ("admin_rc", "admin_rc@test.com", "ADMIN"),
            ("hr_rc", "hr_rc@test.com", "HR"),
            ("emp_rc", "emp_rc@test.com", "EMPLOYEE"),
        ]
        for user_id, email, role in users_to_create:
            existing = session.query(User).filter(User.user_id == user_id).first()
            if not existing:
                user = User(
                    user_id=user_id,
                    email=email,
                    hashed_password=hash_password("password123"),
                    role=role,
                    is_active=True
                )
                session.add(user)
        session.commit()
    yield


def get_token_headers(user_id: str, role: str):
    token = create_access_token(data={"sub": user_id, "role": role})
    return {"Authorization": f"Bearer {token}"}


def test_currency_formatter_standard_amount():
    result = format_indian_currency(Decimal("150000.00"))
    assert "1,50,000" in result


def test_currency_formatter_zero_amount():
    result = format_indian_currency(Decimal("0.00"))
    assert "0.00" in result


def test_currency_formatter_crores_amount():
    result = format_indian_currency(Decimal("12345678.90"))
    assert "1,23,45,678.90" in result


def test_currency_formatter_small_paise_amount():
    result = format_indian_currency(Decimal("45.50"))
    assert "45.50" in result


def test_currency_formatter_negative_amount():
    result = format_indian_currency(Decimal("-5000.00"))
    assert "-5,000.00" in result


def test_job_service_initial_state():
    job_id = BackgroundJobService.create_18_month_payroll_job(operator_id="AUTO_TEST")
    progress = BackgroundJobService.get_job_progress(job_id)
    assert progress is not None
    assert progress["job_id"] == job_id
    assert progress["status"] in ["PENDING", "PROCESSING", "COMPLETED"]
    assert progress["total_steps"] == 18


def test_job_service_unknown_job_returns_none():
    progress = BackgroundJobService.get_job_progress("invalid-job-id-9999")
    assert progress is None


def test_rbac_admin_can_access_bulk_job():
    headers = get_token_headers("admin_rc", "ADMIN")
    response = client.post("/api/v1/payroll-runs/bulk-18-months/async", headers=headers)
    assert response.status_code == 202


def test_rbac_hr_can_access_bulk_job():
    headers = get_token_headers("hr_rc", "HR")
    response = client.post("/api/v1/payroll-runs/bulk-18-months/async", headers=headers)
    assert response.status_code == 202


def test_rbac_employee_forbidden_from_bulk_job():
    headers = get_token_headers("emp_rc", "EMPLOYEE")
    response = client.post("/api/v1/payroll-runs/bulk-18-months/async", headers=headers)
    assert response.status_code == 403


def test_rbac_expired_or_invalid_token_rejected():
    headers = {"Authorization": "Bearer invalid.token.payload"}
    response = client.post("/api/v1/payroll-runs/bulk-18-months/async", headers=headers)
    assert response.status_code in [401, 403]


def test_api_v1_departments_list_structure():
    response = client.get("/api/v1/departments")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data["departments"], list)
    assert len(data["departments"]) == data["count"]


def test_root_health_check_payload():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_job_progress_percentage_bounds():
    headers = get_token_headers("admin_rc", "ADMIN")
    res = client.post("/api/v1/payroll-runs/bulk-18-months/async", headers=headers)
    job_id = res.json()["job_id"]
    prog_res = client.get(f"/api/v1/payroll-runs/jobs/{job_id}/progress", headers=headers)
    pct = prog_res.json()["progress_percent"]
    assert 0.0 <= pct <= 100.0