"""
Automated Pytest Suite for Task 4: Employee & Team APIs.
Validates pagination, keyword search, department filtering, data privacy,
single employee CRUD operations, compliant soft deletion, and team hierarchy.
"""

from fastapi.testclient import TestClient
import pytest
from app.database import get_database_session
from app.main import app
from app.models.employee import Employee
from sqlalchemy import select


@pytest.fixture(scope="module")
def api_test_client():
    """
    Creates and yields an isolated FastAPI TestClient instance.
    """
    with TestClient(app) as test_client:
        yield test_client


# ------------------------------------------------------------------------------
# 1. PAGINATION TESTS
# ------------------------------------------------------------------------------
def test_get_employees_paginated_default_page_and_size(api_test_client):
    """
    Verifies that GET /employees defaults to page 1 and page_size 20,
    returning accurate total_count and total_pages metadata.
    """
    http_response = api_test_client.get("/api/v1/employees")
    assert http_response.status_code == 200

    response_payload = http_response.json()
    assert response_payload["total_count"] == 745
    assert response_payload["page"] == 1
    assert response_payload["page_size"] == 20
    assert response_payload["total_pages"] == 38
    assert len(response_payload["items"]) == 20


def test_get_employees_paginated_custom_slice(api_test_client):
    """
    Verifies that custom page and page_size parameters slice the workforce directory correctly.
    """
    http_response = api_test_client.get("/api/v1/employees?page=2&page_size=10")
    assert http_response.status_code == 200

    response_payload = http_response.json()
    assert response_payload["page"] == 2
    assert response_payload["page_size"] == 10
    assert len(response_payload["items"]) == 10
    assert response_payload["items"][0]["employee_id"] == "EMP-0011"


# ------------------------------------------------------------------------------
# 2. PRIVACY REQUIREMENT TEST
# ------------------------------------------------------------------------------
def test_get_employees_privacy_omits_sensitive_date_of_birth(api_test_client):
    """
    CRITICAL PRIVACY TEST:
    Verifies that GET /employees list response strictly omits sensitive date_of_birth
    from every returned workforce directory item.
    """
    http_response = api_test_client.get("/api/v1/employees?page=1&page_size=20")
    assert http_response.status_code == 200

    workforce_items = http_response.json()["items"]
    for employee_summary in workforce_items:
        assert (
            "date_of_birth" not in employee_summary
        ), "SECURITY VIOLATION: date_of_birth must not appear in directory listings!"


# ------------------------------------------------------------------------------
# 3. SEARCH & FILTER TESTS
# ------------------------------------------------------------------------------
def test_get_employees_search_by_name(api_test_client):
    """
    Verifies that keyword search returns only employees matching the query name.
    """
    http_response = api_test_client.get("/api/v1/employees?search=Ganesh")
    assert http_response.status_code == 200

    search_results = http_response.json()
    assert search_results["total_count"] == 8
    for employee_record in search_results["items"]:
        name_or_email_contains_keyword = (
            "ganesh" in employee_record["first_name"].lower()
            or "ganesh" in employee_record["last_name"].lower()
            or "ganesh" in employee_record["work_email"].lower()
        )
        assert name_or_email_contains_keyword


def test_get_employees_search_case_insensitivity(api_test_client):
    """
    Verifies that text keyword search is completely case-insensitive.
    """
    uppercase_response = api_test_client.get("/api/v1/employees?search=GANESH")
    lowercase_response = api_test_client.get("/api/v1/employees?search=ganesh")

    assert uppercase_response.status_code == 200
    assert lowercase_response.status_code == 200
    assert (
        uppercase_response.json()["total_count"]
        == lowercase_response.json()["total_count"]
    )


def test_get_employees_department_filter(api_test_client):
    """
    Verifies that department_id query parameter accurately restricts results to target department.
    """
    http_response = api_test_client.get("/api/v1/employees?department_id=D00")
    assert http_response.status_code == 200

    filter_results = http_response.json()
    assert filter_results["total_count"] == 1
    assert filter_results["items"][0]["department_id"] == "D00"
    assert filter_results["items"][0]["full_name"] == "Tejas Chowdhury"


# ------------------------------------------------------------------------------
# 4. SINGLE EMPLOYEE LOOKUP TESTS
# ------------------------------------------------------------------------------
def test_get_single_employee_success_includes_date_of_birth(api_test_client):
    """
    Verifies that GET /employees/{id} returns the full profile including date_of_birth.
    """
    http_response = api_test_client.get("/api/v1/employees/EMP-0001")
    assert http_response.status_code == 200

    employee_profile = http_response.json()
    assert employee_profile["employee_id"] == "EMP-0001"
    assert employee_profile["full_name"] == "Ganesh Murthy"
    assert "date_of_birth" in employee_profile
    assert employee_profile["date_of_birth"] == "1989-10-08"


def test_get_single_employee_unknown_id_returns_404(api_test_client):
    """
    Verifies that querying a non-existent employee ID returns HTTP 404 Not Found.
    """
    http_response = api_test_client.get("/api/v1/employees/EMP-9999")
    assert http_response.status_code == 404
    assert "not found" in http_response.json()["detail"].lower()


# ------------------------------------------------------------------------------
# 5. CREATE EMPLOYEE TESTS (POST 201 & 422)
# ------------------------------------------------------------------------------
def test_create_employee_success_returns_201(api_test_client):
    """
    Verifies creating a new employee with valid payload returns HTTP 201 Created
    and an auto-generated employee identifier.
    """
    creation_payload = {
        "first_name": "Priya",
        "last_name": "Raman",
        "work_email": "priya.raman.autotest@znova-demo.example",
        "gender": "Female",
        "date_of_birth": "1997-04-20",
        "hire_date": "2024-02-01",
        "department_id": "D01",
        "role_id": "R002",
        "work_location": "Bangalore",
        "work_mode": "Hybrid",
    }

    http_response = api_test_client.post("/api/v1/employees", json=creation_payload)
    assert http_response.status_code == 201

    created_employee = http_response.json()
    assigned_id = created_employee["employee_id"]
    assert assigned_id.startswith("EMP-")
    assert created_employee["full_name"] == "Priya Raman"
    assert created_employee["work_email"] == "priya.raman.autotest@znova-demo.example"

    # Clean up test-created record from database
    session_generator = get_database_session()
    cleanup_session = next(session_generator)
    try:
        created_record = cleanup_session.scalar(
            select(Employee).where(Employee.employee_id == assigned_id)
        )
        if created_record:
            cleanup_session.delete(created_record)
            cleanup_session.commit()
    finally:
        cleanup_session.close()


def test_create_employee_bad_email_returns_422(api_test_client):
    """
    Verifies that submitting invalid email syntax triggers HTTP 422 Unprocessable Entity.
    """
    invalid_payload = {
        "first_name": "Bad",
        "last_name": "Data",
        "work_email": "not-an-email-address",
        "gender": "Male",
        "date_of_birth": "1995-01-01",
        "department_id": "D01",
        "role_id": "R002",
    }

    http_response = api_test_client.post("/api/v1/employees", json=invalid_payload)
    assert http_response.status_code == 422


# ------------------------------------------------------------------------------
# 6. PATCH & SOFT DELETE TESTS
# ------------------------------------------------------------------------------
def test_patch_employee_updates_fields(api_test_client):
    """
    Verifies that PATCH /employees/{id} modifies only provided fields.
    """
    update_payload = {"work_location": "Hyderabad", "work_mode": "Remote"}
    http_response = api_test_client.patch(
        "/api/v1/employees/EMP-0002", json=update_payload
    )
    assert http_response.status_code == 200

    updated_profile = http_response.json()
    assert updated_profile["work_location"] == "Hyderabad"
    assert updated_profile["work_mode"] == "Remote"

    # Revert to original
    revert_payload = {"work_location": "Bangalore", "work_mode": "Hybrid"}
    api_test_client.patch("/api/v1/employees/EMP-0002", json=revert_payload)


def test_soft_delete_preserves_row_and_sets_exit_date(api_test_client):
    """
    CRITICAL AUDIT & PAYROLL TEST:
    Verifies that DELETE /employees/{id} performs a soft-delete:
    Sets exit_date and Resigned status without removing the database row.
    """
    # 1. Create a temporary employee for soft-delete testing
    temp_payload = {
        "first_name": "Temporary",
        "last_name": "Offboardee",
        "work_email": "temp.offboardee@znova-demo.example",
        "gender": "Male",
        "date_of_birth": "1994-08-12",
        "department_id": "D01",
        "role_id": "R002",
    }
    create_response = api_test_client.post("/api/v1/employees", json=temp_payload)
    assert create_response.status_code == 201
    temporary_employee_id = create_response.json()["employee_id"]

    # 2. Execute soft delete
    delete_response = api_test_client.delete(f"/api/v1/employees/{temporary_employee_id}")
    assert delete_response.status_code == 200

    soft_deleted_data = delete_response.json()
    assert soft_deleted_data["exit_date"] is not None
    assert soft_deleted_data["employment_status"] == "Resigned"

    # 3. Verify row STILL exists in the database
    get_response = api_test_client.get(f"/api/v1/employees/{temporary_employee_id}")
    assert get_response.status_code == 200, "Historical record must remain in database!"

    # Clean up test-created record
    session_generator = get_database_session()
    cleanup_session = next(session_generator)
    try:
        created_record = cleanup_session.scalar(
            select(Employee).where(Employee.employee_id == temporary_employee_id)
        )
        if created_record:
            cleanup_session.delete(created_record)
            cleanup_session.commit()
    finally:
        cleanup_session.close()


# ------------------------------------------------------------------------------
# 7. MANAGER TEAM HIERARCHY TESTS
# ------------------------------------------------------------------------------
def test_get_manager_team_returns_direct_reports(api_test_client):
    """
    Verifies that GET /employees/{id}/team returns direct reports.
    """
    http_response = api_test_client.get("/api/v1/employees/EMP-0124/team")
    assert http_response.status_code == 200

    direct_reports = http_response.json()
    assert len(direct_reports) == 10
    for team_member in direct_reports:
        assert team_member["manager_id"] == "EMP-0124"
        assert "date_of_birth" not in team_member


def test_get_manager_team_unknown_manager_returns_404(api_test_client):
    """
    Verifies that requesting team for an unknown manager returns HTTP 404.
    """
    http_response = api_test_client.get("/api/v1/employees/EMP-9999/team")
    assert http_response.status_code == 404
    assert "not found" in http_response.json()["detail"].lower()
