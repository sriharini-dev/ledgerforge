"""
API & RBAC Security Tests for Tax Slabs and Configurable Rules (LF-14: Step 3)
=============================================================================
Verifies:
1. Only ADMIN can update tax slabs and parameters (HR & Employee get 403 Forbidden).
2. Past finalized/approved months cannot be altered (immutability).
3. Changing a slab changes tax on a rerun for an employee in an open month.
4. Restoring slab returns tax to original baseline value.
"""

from decimal import Decimal
import pytest
from starlette.testclient import TestClient

from app.main import app
from app.database import DatabaseSessionFactory
from app.models.payroll_run import PayrollRun, PayrollItem
from app.models.tax_slabs import TaxSlab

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
def hr_headers():
    token = get_token("hr@ledgerforge.io", "HrPassword@123")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="module")
def employee_headers():
    token = get_token("employee1@ledgerforge.io", "EmployeePassword@123")
    return {"Authorization": f"Bearer {token}"}


def test_list_tax_slabs_accessible_to_hr_and_admin(admin_headers, hr_headers):
    """Both Admin and HR can view tax slabs."""
    res_admin = client.get("/tax/slabs", headers=admin_headers)
    assert res_admin.status_code == 200
    slabs = res_admin.json()
    assert len(slabs) >= 6

    res_hr = client.get("/tax/slabs", headers=hr_headers)
    assert res_hr.status_code == 200


def test_employee_cannot_update_tax_slab_returns_403(employee_headers):
    """Completion Checklist: Only Admin can change rules. Employee gets 403 Forbidden."""
    res = client.put(
        "/tax/slabs/2",
        json={"rate": 0.08},
        headers=employee_headers,
    )
    assert res.status_code == 403
    assert "Access forbidden" in res.json()["detail"]


def test_hr_cannot_update_tax_slab_returns_403(hr_headers):
    """HR role cannot update tax slabs, returning 403 Forbidden."""
    res = client.put(
        "/tax/slabs/2",
        json={"rate": 0.08},
        headers=hr_headers,
    )
    assert res.status_code == 403
    assert "Access forbidden" in res.json()["detail"]


def test_past_finalized_months_are_not_altered(admin_headers):
    """Completion Checklist: Past months are not altered (Immutability)."""
    # PR-2025-04 is APPROVED and posted
    res_locked = client.post("/tax/recalculate-month/2025-04", headers=admin_headers)
    assert res_locked.status_code == 400
    assert "Past months are immutable" in res_locked.json()["detail"]


def test_admin_can_update_slab_rerun_month_and_restore(admin_headers):
    """
    Checklist Requirement:
    - Admin updates slab
    - Rerun one month and show tax changed
    - Change slab back to original
    """
    session = DatabaseSessionFactory()
    try:
        # Ensure clean initial state (5% for slab 2)
        slab_2 = session.query(TaxSlab).filter(TaxSlab.id == 2).first()
        assert slab_2 is not None
        slab_2.rate = Decimal("0.0500")
        session.commit()
        original_rate = 0.0500
    finally:
        session.close()

    try:
        # Step A: Initialize and process draft month 2025-06
        res_draft = client.post("/payroll-runs/2025-06/draft", headers=admin_headers)
        assert res_draft.status_code in [200, 201]

        res_proc = client.post("/payroll-runs/2025-06/process", headers=admin_headers)
        assert res_proc.status_code == 200

        # Step B: Baseline calculation with default 5% slab
        res_recalc_base = client.post("/tax/recalculate-month/2025-06", headers=admin_headers)
        assert res_recalc_base.status_code == 200

        session = DatabaseSessionFactory()
        try:
            item_base = (
                session.query(PayrollItem)
                .filter(PayrollItem.run_id == "PR-2025-06", PayrollItem.employee_id == "EMP-0002")
                .first()
            )
            assert item_base is not None
            baseline_tds = item_base.tds
            assert baseline_tds == Decimal("11224.11")
        finally:
            session.close()

        # Step C: Admin changes slab 2 rate from 5% to 10%
        res_update = client.put(
            "/tax/slabs/2",
            json={"rate": 0.1000},
            headers=admin_headers,
        )
        assert res_update.status_code == 200
        assert float(res_update.json()["rate"]) == 0.1000

        # Step D: Rerun tax calculation for 2025-06 with 10% slab
        res_recalc_mod = client.post("/tax/recalculate-month/2025-06", headers=admin_headers)
        assert res_recalc_mod.status_code == 200

        session = DatabaseSessionFactory()
        try:
            item_mod = (
                session.query(PayrollItem)
                .filter(PayrollItem.run_id == "PR-2025-06", PayrollItem.employee_id == "EMP-0002")
                .first()
            )
            modified_tds = item_mod.tds
            # Evidence: Changing a slab changes tax on a rerun!
            assert modified_tds > baseline_tds, f"Expected modified TDS {modified_tds} > {baseline_tds}"
            assert modified_tds == Decimal("12928.55")
        finally:
            session.close()

        # Step E: Restore slab 2 back to original 5%
        res_restore = client.put(
            "/tax/slabs/2",
            json={"rate": original_rate},
            headers=admin_headers,
        )
        assert res_restore.status_code == 200
        assert float(res_restore.json()["rate"]) == original_rate

        # Step F: Rerun again and confirm TDS is restored to baseline
        res_recalc_back = client.post("/tax/recalculate-month/2025-06", headers=admin_headers)
        assert res_recalc_back.status_code == 200

        session = DatabaseSessionFactory()
        try:
            item_restored = (
                session.query(PayrollItem)
                .filter(PayrollItem.run_id == "PR-2025-06", PayrollItem.employee_id == "EMP-0002")
                .first()
            )
            assert item_restored.tds == baseline_tds
        finally:
            session.close()

    finally:
        # Guarantee restoration
        session = DatabaseSessionFactory()
        try:
            slab_2 = session.query(TaxSlab).filter(TaxSlab.id == 2).first()
            if slab_2:
                slab_2.rate = Decimal("0.0500")
                session.commit()
        finally:
            session.close()
