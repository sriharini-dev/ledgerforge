import pytest
from starlette.testclient import TestClient
from app.main import app
from app.database import DatabaseSessionFactory
from app.models.payroll_run import PayrollRun, PayrollItem

client = TestClient(app)

from app.core.security import create_access_token


@pytest.fixture(autouse=True)
def authenticate_client():
    token = create_access_token(data={"sub": "USR-ADMIN-01", "role": "ADMIN"})
    client.headers["Authorization"] = f"Bearer {token}"
    yield
    client.headers.pop("Authorization", None)



@pytest.fixture(autouse=True)
def clean_test_payroll_runs():
    with DatabaseSessionFactory() as session:
        session.query(PayrollItem).filter(PayrollItem.run_id.in_(["PR-2025-06", "PR-2025-07"])).delete()
        session.query(PayrollRun).filter(PayrollRun.run_id.in_(["PR-2025-06", "PR-2025-07"])).delete()
        session.commit()
    yield
    with DatabaseSessionFactory() as session:
        session.query(PayrollItem).filter(PayrollItem.run_id.in_(["PR-2025-06", "PR-2025-07"])).delete()
        session.query(PayrollRun).filter(PayrollRun.run_id.in_(["PR-2025-06", "PR-2025-07"])).delete()
        session.commit()


def test_api_payroll_run_flow_and_double_click_prevention():
    month = "2025-06"

    draft_res = client.post(f"/api/v1/payroll-runs/{month}/draft?run_by=HR_ADMIN")
    assert draft_res.status_code == 201
    assert draft_res.json()["status"] == "DRAFT"
    assert draft_res.json()["run_id"] == f"PR-{month}"

    approve_fail_res = client.post(f"/api/v1/payroll-runs/{month}/approve-and-post", json={"approver_id": "MGR-0099"})
    assert approve_fail_res.status_code == 400

    process_res = client.post(f"/api/v1/payroll-runs/{month}/process?run_by=HR_ADMIN")
    assert process_res.status_code == 200
    assert process_res.json()["status"] == "PROCESSED"
    assert process_res.json()["employees_paid"] == 392

    first_click_res = client.post(f"/api/v1/payroll-runs/{month}/approve-and-post", json={"approver_id": "MGR-0099"})
    assert first_click_res.status_code == 200
    assert first_click_res.json()["status"] == "APPROVED"
    assert first_click_res.json()["journal_entry_id"] is not None

    second_click_res = client.post(f"/api/v1/payroll-runs/{month}/approve-and-post", json={"approver_id": "MGR-0099"})
    assert second_click_res.status_code == 409
    assert "Duplicate posting rejected" in second_click_res.json()["detail"]


def test_api_payroll_run_reversal_flow():
    month = "2025-07"

    client.post(f"/api/v1/payroll-runs/{month}/process?run_by=HR_ADMIN")
    client.post(f"/api/v1/payroll-runs/{month}/approve-and-post", json={"approver_id": "MGR-0099"})

    reverse_res = client.post(f"/api/v1/payroll-runs/{month}/reverse", json={
        "reversal_reason": "Auditing payroll adjustment",
        "operator_id": "AUDITOR-01"
    })
    assert reverse_res.status_code == 200
    assert reverse_res.json()["status"] == "REVERSED"

    repeat_reverse_res = client.post(f"/api/v1/payroll-runs/{month}/reverse", json={
        "reversal_reason": "Auditing payroll adjustment again",
        "operator_id": "AUDITOR-01"
    })
    assert repeat_reverse_res.status_code == 409
