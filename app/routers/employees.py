"""
LedgerForge Workforce Management System.
Module: app.routers.employees
Purpose: RESTful API routing and database operations for employee workforce records.

This module provides enterprise-grade, highly readable, and verbose endpoints
for querying, paginating, searching, filtering, creating, updating, and soft-deleting
company employee profiles.
"""

from datetime import date
import math
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.database import get_database_session
from app.models.employee import Employee
from app.schemas.employee import (
    EmployeeCreate,
    EmployeeDetailResponse,
    EmployeeListItemResponse,
    EmployeeUpdate,
    PaginatedEmployeeResponse,
)

# ------------------------------------------------------------------------------
# ROUTER CONFIGURATION
# ------------------------------------------------------------------------------
employees_router = APIRouter(
    prefix="/employees",
    tags=["Employees"],
)


# ------------------------------------------------------------------------------
# ENDPOINT 1: GET /employees (Workforce Directory with Pagination, Search & Filters)
# ------------------------------------------------------------------------------
@employees_router.get(
    path="",
    response_model=PaginatedEmployeeResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve paginated list of company employees with search and department filter",
    description=(
        "Retrieves a slice of employee directory records using 1-indexed pagination. "
        "Supports flexible, case-insensitive substring searching across first name, last name, "
        "full name, and corporate email address. "
        "Supports exact department filtering by department code identifier (e.g., 'D01'). "
        "Strictly enforces corporate data privacy by excluding sensitive personal attributes "
        "such as date_of_birth from general workforce directory responses."
    ),
)
def list_employees_paginated(
    requested_page_number: int = Query(
        default=1,
        alias="page",
        ge=1,
        description="The 1-indexed page number to display (must be greater than or equal to 1).",
    ),
    requested_records_per_page: int = Query(
        default=20,
        alias="page_size",
        ge=1,
        le=100,
        description="The maximum number of employee records to display on a single page (between 1 and 100).",
    ),
    optional_search_query_keyword: Optional[str] = Query(
        default=None,
        alias="search",
        description="Optional case-insensitive text keyword to search across first name, last name, full name, or corporate email.",
    ),
    optional_department_id_filter: Optional[str] = Query(
        default=None,
        alias="department_id",
        description="Optional department identifier code (e.g. 'D01' for Engineering) to filter workforce records.",
    ),
    active_database_session: Session = Depends(get_database_session),
) -> PaginatedEmployeeResponse:
    """
    Executes a paginated, keyword-searchable, and department-filtered database query.

    Algorithm:
    ----------
    1. Collect dynamic filter expressions (search keyword and/or department_id).
    2. Count matching employee records in the database.
    3. Compute total page count using ceiling division.
    4. Calculate SQL offset: (page - 1) * page_size.
    5. Fetch the specific slice ordered stably by employee_id ascending.
    6. Convert model instances to Pydantic models (omitting sensitive date_of_birth).
    """

    # --------------------------------------------------------------------------
    # Step 1: Collect dynamic query filter conditions
    # --------------------------------------------------------------------------
    active_filter_expressions = []

    # Phase A: Keyword text search filter (Name or Corporate Email)
    if (
        optional_search_query_keyword is not None
        and optional_search_query_keyword.strip() != ""
    ):
        sanitized_search_keyword: str = optional_search_query_keyword.strip()
        search_wildcard_pattern: str = f"%{sanitized_search_keyword}%"

        combined_search_condition = or_(
            Employee.first_name.ilike(search_wildcard_pattern),
            Employee.last_name.ilike(search_wildcard_pattern),
            Employee.full_name.ilike(search_wildcard_pattern),
            Employee.work_email.ilike(search_wildcard_pattern),
        )
        active_filter_expressions.append(combined_search_condition)

    # Phase B: Department ID exact filter (e.g. 'D01')
    if (
        optional_department_id_filter is not None
        and optional_department_id_filter.strip() != ""
    ):
        sanitized_department_identifier: str = optional_department_id_filter.strip()
        department_match_condition = (
            Employee.department_id == sanitized_department_identifier
        )
        active_filter_expressions.append(department_match_condition)

    # --------------------------------------------------------------------------
    # Step 2: Count total matching employee records in the database
    # --------------------------------------------------------------------------
    total_employee_records_count_query = select(func.count(Employee.employee_id))
    if active_filter_expressions:
        total_employee_records_count_query = (
            total_employee_records_count_query.where(*active_filter_expressions)
        )

    total_employee_records_count: int = (
        active_database_session.scalar(total_employee_records_count_query) or 0
    )

    # --------------------------------------------------------------------------
    # Step 3: Compute the total number of pages using mathematical ceiling division
    # --------------------------------------------------------------------------
    if total_employee_records_count > 0:
        calculated_maximum_page_count: int = math.ceil(
            total_employee_records_count / requested_records_per_page
        )
    else:
        calculated_maximum_page_count = 0

    # --------------------------------------------------------------------------
    # Step 4: Compute the database query offset (number of previous rows to skip)
    # --------------------------------------------------------------------------
    database_query_skip_offset: int = (
        requested_page_number - 1
    ) * requested_records_per_page

    # --------------------------------------------------------------------------
    # Step 5: Execute the SQL SELECT query with dynamic filters and ascending sort
    # --------------------------------------------------------------------------
    paginated_employee_select_query = select(Employee)

    if active_filter_expressions:
        paginated_employee_select_query = paginated_employee_select_query.where(
            *active_filter_expressions
        )

    paginated_employee_select_query = (
        paginated_employee_select_query.order_by(Employee.employee_id.asc())
        .offset(database_query_skip_offset)
        .limit(requested_records_per_page)
    )

    database_employee_model_instances = active_database_session.scalars(
        paginated_employee_select_query
    ).all()

    # --------------------------------------------------------------------------
    # Step 6: Serialize database ORM entities into sanitized Pydantic schemas.
    # Note: EmployeeListItemResponse strictly excludes date_of_birth.
    # --------------------------------------------------------------------------
    serialized_employee_list_items = [
        EmployeeListItemResponse.model_validate(database_employee_instance)
        for database_employee_instance in database_employee_model_instances
    ]

    # --------------------------------------------------------------------------
    # Step 7: Construct and return the fully documented pagination response envelope
    # --------------------------------------------------------------------------
    return PaginatedEmployeeResponse(
        items=serialized_employee_list_items,
        total_count=total_employee_records_count,
        page=requested_page_number,
        page_size=requested_records_per_page,
        total_pages=calculated_maximum_page_count,
    )


# ------------------------------------------------------------------------------
# ENDPOINT 2: GET /employees/{employee_id} (Single Employee Full Profile)
# ------------------------------------------------------------------------------
@employees_router.get(
    path="/{employee_id}",
    response_model=EmployeeDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve single employee profile by ID",
    description="Fetches complete profile details for a single employee, including sensitive attributes like date_of_birth.",
)
def get_single_employee_by_id(
    employee_id: str = Path(
        ...,
        description="The unique employee identifier (e.g., 'EMP-0001').",
    ),
    active_database_session: Session = Depends(get_database_session),
) -> EmployeeDetailResponse:
    """
    Looks up an individual employee by primary key identifier.
    Returns HTTP 404 Not Found if no corresponding record exists.
    """
    employee_lookup_query = select(Employee).where(Employee.employee_id == employee_id)
    retrieved_employee_instance: Optional[Employee] = active_database_session.scalar(
        employee_lookup_query
    )

    if retrieved_employee_instance is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Employee with identifier '{employee_id}' was not found in the workforce directory.",
        )

    return EmployeeDetailResponse.model_validate(retrieved_employee_instance)


# ------------------------------------------------------------------------------
# ENDPOINT 3: POST /employees (Create New Employee with Auto-ID & Validation)
# ------------------------------------------------------------------------------
@employees_router.post(
    path="",
    response_model=EmployeeDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new employee profile",
    description="Validates incoming payload via Pydantic, auto-generates the next employee ID, and persists to database.",
)
def create_new_employee(
    new_employee_payload: EmployeeCreate,
    active_database_session: Session = Depends(get_database_session),
) -> EmployeeDetailResponse:
    """
    Inserts a newly onboarded employee into the corporate database.

    Steps:
    ------
    1. Check if the work_email is already in use (enforce unique corporate emails).
    2. Auto-generate the next sequential employee identifier (e.g. EMP-0746).
    3. Calculate the concatenated full name from first_name and last_name.
    4. Commit record to database and return HTTP 201 Created.
    """

    # 1. Enforce unique corporate work email
    email_uniqueness_check_query = select(Employee.employee_id).where(
        Employee.work_email == new_employee_payload.work_email
    )
    conflicting_existing_employee_id: Optional[str] = active_database_session.scalar(
        email_uniqueness_check_query
    )
    if conflicting_existing_employee_id is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"An employee with corporate email '{new_employee_payload.work_email}' already exists (ID: {conflicting_existing_employee_id}).",
        )

    # 2. Determine the next sequential employee ID
    highest_employee_id_query = (
        select(Employee.employee_id)
        .order_by(Employee.employee_id.desc())
        .limit(1)
    )
    highest_existing_employee_id: Optional[str] = active_database_session.scalar(
        highest_employee_id_query
    )
    if highest_existing_employee_id and highest_existing_employee_id.startswith("EMP-"):
        highest_numeric_portion = int(highest_existing_employee_id.replace("EMP-", ""))
        next_assigned_employee_id = f"EMP-{highest_numeric_portion + 1:04d}"
    else:
        next_assigned_employee_id = "EMP-0001"

    # 3. Concatenate full legal name
    concatenated_full_name: str = (
        f"{new_employee_payload.first_name} {new_employee_payload.last_name}"
    )

    # 4. Construct database model instance
    new_employee_model_instance = Employee(
        employee_id=next_assigned_employee_id,
        first_name=new_employee_payload.first_name,
        last_name=new_employee_payload.last_name,
        full_name=concatenated_full_name,
        work_email=str(new_employee_payload.work_email),
        gender=new_employee_payload.gender,
        date_of_birth=new_employee_payload.date_of_birth,
        hire_date=new_employee_payload.hire_date,
        employment_status=new_employee_payload.employment_status,
        employment_type=new_employee_payload.employment_type,
        department_id=new_employee_payload.department_id,
        role_id=new_employee_payload.role_id,
        manager_id=new_employee_payload.manager_id,
        work_location=new_employee_payload.work_location,
        work_mode=new_employee_payload.work_mode,
        highest_education=new_employee_payload.highest_education,
        prior_experience_years=new_employee_payload.prior_experience_years,
        career_gap_months=new_employee_payload.career_gap_months,
        commute_distance_km=new_employee_payload.commute_distance_km,
        pf_applicable=new_employee_payload.pf_applicable,
        esi_applicable=new_employee_payload.esi_applicable,
        notice_period_days=new_employee_payload.notice_period_days,
        created_at=date.today(),
    )

    # 5. Persist to database atomically
    active_database_session.add(new_employee_model_instance)
    active_database_session.commit()
    active_database_session.refresh(new_employee_model_instance)

    return EmployeeDetailResponse.model_validate(new_employee_model_instance)


# ------------------------------------------------------------------------------
# ENDPOINT 4: PATCH /employees/{employee_id} (Partial Profile Update)
# ------------------------------------------------------------------------------
@employees_router.patch(
    path="/{employee_id}",
    response_model=EmployeeDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Partially update an existing employee profile",
    description="Updates only the fields provided in the request body. Preserves all other existing attributes.",
)
def update_existing_employee_partial(
    employee_id: str = Path(
        ...,
        description="The unique employee identifier of the record to update.",
    ),
    employee_update_payload: EmployeeUpdate = ...,
    active_database_session: Session = Depends(get_database_session),
) -> EmployeeDetailResponse:
    """
    Applies partial modifications to an existing employee profile.
    """
    employee_lookup_query = select(Employee).where(Employee.employee_id == employee_id)
    retrieved_employee_instance: Optional[Employee] = active_database_session.scalar(
        employee_lookup_query
    )

    if retrieved_employee_instance is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Employee with identifier '{employee_id}' was not found in the workforce directory.",
        )

    # Extract only fields explicitly sent by caller (exclude unset fields)
    provided_update_fields = employee_update_payload.model_dump(exclude_unset=True)

    # Update individual model attributes
    for field_name, updated_value in provided_update_fields.items():
        if field_name == "work_email" and updated_value is not None:
            updated_value = str(updated_value)
        setattr(retrieved_employee_instance, field_name, updated_value)

    # If first_name or last_name changed, recalculate full_name
    if "first_name" in provided_update_fields or "last_name" in provided_update_fields:
        retrieved_employee_instance.full_name = (
            f"{retrieved_employee_instance.first_name} {retrieved_employee_instance.last_name}"
        )

    active_database_session.commit()
    active_database_session.refresh(retrieved_employee_instance)

    return EmployeeDetailResponse.model_validate(retrieved_employee_instance)


# ------------------------------------------------------------------------------
# ENDPOINT 5: DELETE /employees/{employee_id} (Soft Delete - Never Destroy History!)
# ------------------------------------------------------------------------------
@employees_router.delete(
    path="/{employee_id}",
    response_model=EmployeeDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Safely offboard an employee via soft delete",
    description=(
        "Performs a soft delete by recording exit_date and updating employment_status to 'Resigned'. "
        "CRITICAL ARCHITECTURAL REQUIREMENT: Does NOT execute SQL DELETE. "
        "Historical payroll, compensation, tax, and journal ledger records depend on the permanence "
        "of employee identifiers for statutory audit compliance."
    ),
)
def soft_delete_employee(
    employee_id: str = Path(
        ...,
        description="The unique employee identifier of the record to offboard.",
    ),
    active_database_session: Session = Depends(get_database_session),
) -> EmployeeDetailResponse:
    """
    Executes a compliant soft-delete on an employee.

    Why payroll requires history:
    ----------------------------
    1. Historical payroll runs reference employee_id via foreign keys.
    2. Tax authorities require 7-10 years of immutable payroll registers.
    3. Erasing an employee record breaks financial ledger balance sheets.
    """
    employee_lookup_query = select(Employee).where(Employee.employee_id == employee_id)
    retrieved_employee_instance: Optional[Employee] = active_database_session.scalar(
        employee_lookup_query
    )

    if retrieved_employee_instance is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Employee with identifier '{employee_id}' was not found in the workforce directory.",
        )

    # Execute soft-delete: record exit date and resigned status
    retrieved_employee_instance.exit_date = date.today()
    retrieved_employee_instance.employment_status = "Resigned"
    retrieved_employee_instance.exit_type = "Voluntary Resignation"
    retrieved_employee_instance.exit_reason = (
        "Employee offboarded via API soft delete endpoint"
    )

    active_database_session.commit()
    active_database_session.refresh(retrieved_employee_instance)

    return EmployeeDetailResponse.model_validate(retrieved_employee_instance)


# ------------------------------------------------------------------------------
# ENDPOINT 6: GET /employees/{employee_id}/team (Manager Reporting Hierarchy)
# ------------------------------------------------------------------------------
@employees_router.get(
    path="/{employee_id}/team",
    response_model=list[EmployeeListItemResponse],
    status_code=status.HTTP_200_OK,
    summary="Retrieve direct reports working under a specific manager",
    description=(
        "Retrieves the list of direct reports assigned to a manager identified by manager_id. "
        "Architectural Rule: Excludes offboarded/resigned employees by default (exit_date is NULL) "
        "because an operational manager's active team only consists of currently working personnel. "
        "Callers may optionally pass include_inactive=true to view historical team alumni."
    ),
)
def get_manager_direct_reports_team(
    employee_id: str = Path(
        ...,
        description="The unique employee identifier of the manager whose team is being queried.",
    ),
    include_inactive_team_members: bool = Query(
        default=False,
        alias="include_inactive",
        description="Whether to include separated, resigned, or inactive former team members.",
    ),
    active_database_session: Session = Depends(get_database_session),
) -> list[EmployeeListItemResponse]:
    """
    Queries direct subordinate reporting team members under a designated manager.

    Validation & Privacy:
    --------------------
    1. Verifies that the manager actually exists (returns 404 if unknown).
    2. Filters subordinates by manager_id == employee_id.
    3. Excludes exited personnel unless explicitly requested.
    4. Serializes output via EmployeeListItemResponse to safeguard sensitive attributes (DOB).
    """
    # 1. Verify manager exists
    manager_verification_query = select(Employee).where(
        Employee.employee_id == employee_id
    )
    verified_manager_instance: Optional[Employee] = active_database_session.scalar(
        manager_verification_query
    )

    if verified_manager_instance is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Manager with identifier '{employee_id}' was not found in the workforce directory.",
        )

    # 2. Query direct reports
    team_members_query = select(Employee).where(Employee.manager_id == employee_id)

    # Filter out exited/resigned members unless caller requests historical alumni
    if not include_inactive_team_members:
        team_members_query = team_members_query.where(
            Employee.exit_date.is_(None)
        )

    team_members_query = team_members_query.order_by(Employee.employee_id.asc())
    retrieved_subordinate_instances = active_database_session.scalars(
        team_members_query
    ).all()

    # 3. Serialize items protecting privacy (no DOB)
    return [
        EmployeeListItemResponse.model_validate(subordinate_instance)
        for subordinate_instance in retrieved_subordinate_instances
    ]
