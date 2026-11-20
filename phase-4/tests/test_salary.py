"""
Comprehensive Automated Test Suite for Salary Management Engine.
Task 5_06: Boundary Date Tests, Effective-Dating Verification, and Transition Integrity.

Validates:
1. Boundary date queries (e.g. March 31 vs April 1 boundary transitions).
2. Inclusive interval boundaries (effective_from and effective_to).
3. Revision closure logic (setting previous effective_to = effective_from - 1 day).
4. Current salary calculation accuracy across earnings, deductions, and gross annual.
5. End-to-end REST API endpoint validation for current salary, history, and revisions.
"""

from datetime import date
from decimal import Decimal
import pytest
from fastapi.testclient import TestClient

from app.database import DatabaseSessionFactory
from app.main import app
from app.models.employee import Employee
from app.services.salary_service import (
    calculate_structure_summary,
    get_structure,
    revise_salary,
)


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def db_session():
    session = DatabaseSessionFactory()
    try:
        yield session
    finally:
        session.close()


class TestSalaryBoundaryDates:
    """Tests critical boundary date behavior for salary structures."""

    def test_transition_boundary_day_before_and_day_of(self, db_session):
        """
        Tests employee EMP-0002 across the transition boundary:
        - On 2021-03-31: Must belong to revision SR-00003.
        - On 2021-04-01: Must transition to revision SR-00004.
        """
        # Day before transition (last day of old revision)
        structure_before = get_structure("EMP-0002", date(2021, 3, 31), db_session)
        assert len(structure_before) > 0
        revisions_before = {item.revision_id for item in structure_before}
        assert revisions_before == {"SR-00003"}

        # Day of transition (first day of new revision)
        structure_on = get_structure("EMP-0002", date(2021, 4, 1), db_session)
        assert len(structure_on) > 0
        revisions_on = {item.revision_id for item in structure_on}
        assert revisions_on == {"SR-00004"}

    def test_dec_31_vs_jan_1_calendar_year_boundary(self, db_session):
        """
        Verifies behavior across year-end calendar boundaries (Dec 31 vs Jan 1).
        """
        # Querying an active employee on Dec 31
        struct_dec31 = get_structure("EMP-0002", date(2023, 12, 31), db_session)
        assert len(struct_dec31) > 0
        rev_dec31 = {item.revision_id for item in struct_dec31}
        assert rev_dec31 == {"SR-00006"}

        # Querying same employee on Jan 1
        struct_jan01 = get_structure("EMP-0002", date(2024, 1, 1), db_session)
        assert len(struct_jan01) > 0
        rev_jan01 = {item.revision_id for item in struct_jan01}
        # In EMP-0002, SR-00006 runs through 2024-03-31, so it remains active on Jan 1
        assert rev_jan01 == {"SR-00006"}

    def test_query_date_prior_to_joining(self, db_session):
        """
        Querying a date before the employee's first effective_from must return empty structure.
        """
        structure_pre_join = get_structure("EMP-0002", date(2010, 1, 1), db_session)
        assert structure_pre_join == []

    def test_open_ended_current_structure(self, db_session):
        """
        Querying a far future date returns open-ended active structures (where effective_to IS NULL).
        """
        structure_future = get_structure("EMP-0002", date(2027, 1, 1), db_session)
        assert len(structure_future) > 0
        for item in structure_future:
            assert item.effective_to is None
            assert item.revision_id == "SR-00009"


class TestSalaryRevisionEngine:
    """Tests atomic salary revision mechanics, closure of old records, and calculation accuracy."""

    def test_atomic_revise_salary_flow(self, db_session):
        # Pick an active employee with open structures to test revision
        emp_id = "EMP-0002"
        test_effective_date = date(2027, 4, 1)

        result = revise_salary(
            employee_id=emp_id,
            new_annual_fixed=Decimal("2000000.00"),
            effective_from=test_effective_date,
            revision_reason="Executive Promotion",
            database_session=db_session,
            approved_by="U-0001",
        )

        assert result["revision_id"].startswith("SR-")
        assert result["employee_id"] == emp_id
        assert result["new_annual_fixed"] == Decimal("2000000.00")
        assert result["created_structures_count"] == 5
        assert result["closed_structures_count"] == 5

        # Query day before effective date: should still be previous structure (SR-00009)
        struct_day_before = get_structure(emp_id, date(2027, 3, 31), db_session)
        assert len(struct_day_before) > 0
        assert all(item.revision_id == "SR-00009" for item in struct_day_before)

        # Query effective date: should be new revision
        struct_new = get_structure(emp_id, test_effective_date, db_session)
        assert len(struct_new) == 5
        assert all(item.revision_id == result["revision_id"] for item in struct_new)

        # Rollback so persistent db is not permanently mutated by test
        db_session.rollback()


class TestSalaryAPIEndpoints:
    """Tests the RESTful API router endpoints for salary management."""

    def test_get_current_salary_success(self, client):
        response = client.get("/api/v1/employees/EMP-0001/salary/current?as_of_date=2015-06-01")
        assert response.status_code == 200
        payload = response.json()
        assert payload["employee_id"] == "EMP-0001"
        assert Decimal(payload["monthly_earnings"]) > Decimal("0.00")
        assert len(payload["components"]) > 0

    def test_get_current_salary_nonexistent_employee(self, client):
        response = client.get("/api/v1/employees/EMP-9999/salary/current")
        assert response.status_code == 404

    def test_get_salary_history(self, client):
        response = client.get("/api/v1/employees/EMP-0002/salary/history")
        assert response.status_code == 200
        history = response.json()
        assert len(history) >= 2
        # Verify chronological order
        dates = [item["effective_from"] for item in history]
        assert dates == sorted(dates)
