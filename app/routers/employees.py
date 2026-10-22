"""
LedgerForge Workforce Management System.
Module: app.routers.employees
Purpose: RESTful API routing and database operations for employee workforce records.

This module provides enterprise-grade, highly readable, and verbose endpoints
for querying, paginating, searching, and filtering company employee profiles.
"""

import math
from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.database import get_database_session
from app.models.employee import Employee
from app.schemas.employee import (
    EmployeeListItemResponse,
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
# ENDPOINT: GET /employees (Workforce Directory with Pagination, Search & Filters)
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
    # Example: If page = 2 and page_size = 20, skip = (2 - 1) * 20 = 20 rows.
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
