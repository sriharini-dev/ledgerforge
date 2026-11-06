"""
Unit & Integration Tests for Statutory Reports (LF-14: Step 4)
=============================================================
Verifies:
1. Generation of PF, ESI, and TDS monthly compliance returns.
2. Report totals equal payroll sums to the exact paisa (variance = 0.00).
3. Role-Based Access Control: Employees cannot access statutory reports (403 Forbidden).
"""

from decimal import Decimal
import pytest
from starlette.testclient import TestClient

from app.main import app
from app.database import DatabaseSessionFactory
from app.models.payroll_run import PayrollRun, PayrollItem
from app.services.statutory_report_service import StatutoryReportService

client = TestClient(app)


def get_token(email: str, password: str) -> str:
    res = client.post("/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}: {res.text}"
    return res.json()["access_token"]


@pytest.fixture(scope="module")
def admin_headers():
    token = get_token("admin@ledgerforge.io", "AdminPassword@123")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="module")
def employee_headers():
    token = get_token("employee1@ledgerforge.io", "EmployeePassword@123")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def db_session():
    session = DatabaseSessionFactory()
    try:
        yield session
    finally:
        session.close()


def test_pf_report_totals_equal_payroll_sums(db_session):
    """Completion Checklist: Report totals equal payroll sums for PF."""
    service = StatutoryReportService(db_session)
    report = service.generate_pf_report("2025-04")

    assert report["payroll_month"] == "2025-04"
    assert report["employee_count"] > 0
    assert report["reconciliation"]["matched"] is True
    assert Decimal(report["reconciliation"]["variance"]) == Decimal("0.00")

    # Manually query payroll items to double check
    items = db_session.query(PayrollItem).filter(PayrollItem.run_id == "PR-2025-04").all()
    actual_ee_pf = sum(item.pf_employee for item in items)
    actual_er_pf = sum(item.pf_employer for item in items)

    assert Decimal(report["total_pf_employee"]) == actual_ee_pf
    assert Decimal(report["total_pf_employer"]) == actual_er_pf
    assert Decimal(report["grand_total_pf"]) == actual_ee_pf + actual_er_pf


def test_esi_report_totals_equal_payroll_sums(db_session):
    """Completion Checklist: Report totals equal payroll sums for ESI."""
    service = StatutoryReportService(db_session)
    report = service.generate_esi_report("2025-04")

    assert report["payroll_month"] == "2025-04"
    assert report["reconciliation"]["matched"] is True
    assert Decimal(report["reconciliation"]["variance"]) == Decimal("0.00")

    items = db_session.query(PayrollItem).filter(PayrollItem.run_id == "PR-2025-04").all()
    actual_ee_esi = sum(item.esi_employee for item in items)
    actual_er_esi = sum(item.esi_employer for item in items)

    assert Decimal(report["total_esi_employee"]) == actual_ee_esi
    assert Decimal(report["total_esi_employer"]) == actual_er_esi
    assert Decimal(report["grand_total_esi"]) == actual_ee_esi + actual_er_esi


def test_tds_report_totals_equal_payroll_sums(db_session):
    """Completion Checklist: Report totals equal payroll sums for TDS."""
    service = StatutoryReportService(db_session)
    report = service.generate_tds_report("2025-04")

    assert report["payroll_month"] == "2025-04"
    assert report["employee_count"] > 0
    assert report["reconciliation"]["matched"] is True
    assert Decimal(report["reconciliation"]["variance"]) == Decimal("0.00")

    items = db_session.query(PayrollItem).filter(PayrollItem.run_id == "PR-2025-04").all()
    actual_tds = sum(item.tds for item in items)

    assert Decimal(report["total_tds_deducted"]) == actual_tds


def test_statutory_summary_report(db_session):
    """Verifies combined statutory compliance summary."""
    service = StatutoryReportService(db_session)
    summary = service.generate_statutory_summary_report("2025-04")

    assert summary["all_reconciliations_passed"] is True
    assert Decimal(summary["total_statutory_remittance_due"]) > Decimal("0.00")


def test_statutory_report_api_endpoints(admin_headers):
    """Verifies API endpoints for PF, ESI, TDS, and Summary reports."""
    for rep in ["pf", "esi", "tds", "summary"]:
        res = client.get(f"/reports/statutory/{rep}?payroll_month=2025-04", headers=admin_headers)
        assert res.status_code == 200, f"Failed for {rep}: {res.text}"
        data = res.json()
        assert "payroll_month" in data
        assert data["payroll_month"] == "2025-04"


def test_employee_cannot_access_statutory_reports(employee_headers):
    """Employees get 403 Forbidden when attempting to access statutory compliance returns."""
    for rep in ["pf", "esi", "tds", "summary"]:
        res = client.get(f"/reports/statutory/{rep}?payroll_month=2025-04", headers=employee_headers)
        assert res.status_code == 403
        assert "Access forbidden" in res.json()["detail"]


def test_nonexistent_payroll_month_returns_404(admin_headers):
    """Requesting reports for uninitialized month returns 404 Not Found."""
    res = client.get("/reports/statutory/pf?payroll_month=2099-12", headers=admin_headers)
    assert res.status_code == 404
