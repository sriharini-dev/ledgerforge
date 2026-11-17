import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database import Base, database_engine, DatabaseSessionFactory
from app.models.user import User
from app.core.security import create_access_token, hash_password

client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_test_database():
    Base.metadata.create_all(bind=database_engine)
    with DatabaseSessionFactory() as session:
        existing_user = session.query(User).filter(User.user_id == "admin_test").first()
        if not existing_user:
            test_admin = User(
                user_id="admin_test",
                email="admin@test.com",
                hashed_password=hash_password("admin123"),
                role="ADMIN",
                is_active=True
            )
            session.add(test_admin)
            session.commit()
    yield


def get_admin_auth_headers():
    token = create_access_token(data={"sub": "admin_test", "role": "ADMIN"})
    return {"Authorization": f"Bearer {token}"}


def test_bulk_18_months_async_endpoint_returns_202():
    headers = get_admin_auth_headers()
    response = client.post(
        "/api/v1/payroll-runs/bulk-18-months/async",
        headers=headers,
        params={"operator_id": "TEST_HR"}
    )
    assert response.status_code == 202
    data = response.json()
    assert "job_id" in data
    assert data["status"] == "ACCEPTED"
    assert "progress_url" in data


def test_job_progress_endpoint_returns_progress():
    headers = get_admin_auth_headers()
    create_response = client.post(
        "/api/v1/payroll-runs/bulk-18-months/async",
        headers=headers,
        params={"operator_id": "TEST_HR"}
    )
    job_id = create_response.json()["job_id"]

    progress_response = client.get(
        f"/api/v1/payroll-runs/jobs/{job_id}/progress",
        headers=headers
    )
    assert progress_response.status_code == 200
    data = progress_response.json()
    assert data["job_id"] == job_id
    assert data["status"] in ["PENDING", "PROCESSING", "COMPLETED"]
    assert "progress_percent" in data


def test_nonexistent_job_returns_404():
    headers = get_admin_auth_headers()
    response = client.get(
        "/api/v1/payroll-runs/jobs/nonexistent-uuid-1234/progress",
        headers=headers
    )
    assert response.status_code == 404


def test_unauthenticated_user_cannot_trigger_bulk_job():
    response = client.post("/api/v1/payroll-runs/bulk-18-months/async")
    assert response.status_code == 401