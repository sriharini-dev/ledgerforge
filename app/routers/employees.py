"""
LedgerForge Workforce Management System.
Module: app.routers.employees
Purpose: RESTful API routing and database operations for employee workforce records.

This module provides enterprise-grade, highly readable, and verbose endpoints
for querying, paginating, searching, and managing company employee profiles.
"""

import math
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, select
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
# ENDPOINT: GET /employees (Paginated Workforce Directory)
# ------------------------------------------------------------------------------
@employees_router.get(
    path="",
    response_model=PaginatedEmployeeResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve paginated list of company employees",
    description=(
        "Retrieves a slice of employee directory records using 1-indexed pagination. "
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
    active_database_session: Session = Depends(get_database_session),
) -> PaginatedEmployeeResponse:
    """
    Executes an explicit, paginated database query against the SQLite/PostgreSQL employees table.

    Pagination Algorithm:
    --------------------
    1. Count total available employee records matching criteria.
    2. Compute the total number of pages: ceiling(total_records / records_per_page).
    3. Calculate the SQL offset (rows to skip): (requested_page_number - 1) * requested_records_per_page.
    4. Fetch the specific slice ordered stably by employee_id ascending.
    5. Convert database model instances into Pydantic models that strip out sensitive fields.

    Parameters:
    -----------
    requested_page_number : int
        The page index requested by the client (HTTP parameter: ?page=1).
    requested_records_per_page : int
        The batch size of records per page (HTTP parameter: ?page_size=20).
    active_database_session : Session
        Dependency-injected SQLAlchemy database connection session.

    Returns:
    --------
    PaginatedEmployeeResponse:
        JSON response envelope containing items list, total count, current page, page size, and total pages.
    """

    # --------------------------------------------------------------------------
    # Step 1: Count total matching employee records in the database
    # --------------------------------------------------------------------------
    total_employee_records_count_query = select(func.count(Employee.employee_id))
    total_employee_records_count: int = (
        active_database_session.scalar(total_employee_records_count_query) or 0
    )

    # --------------------------------------------------------------------------
    # Step 2: Compute the total number of pages using mathematical ceiling division
    # --------------------------------------------------------------------------
    if total_employee_records_count > 0:
        calculated_maximum_page_count: int = math.ceil(
            total_employee_records_count / requested_records_per_page
        )
    else:
        calculated_maximum_page_count = 0

    # --------------------------------------------------------------------------
    # Step 3: Compute the database query offset (number of previous rows to skip)
    # Example: If page = 2 and page_size = 20, skip = (2 - 1) * 20 = 20 rows.
    # --------------------------------------------------------------------------
    database_query_skip_offset: int = (
        requested_page_number - 1
    ) * requested_records_per_page

    # --------------------------------------------------------------------------
    # Step 4: Execute the SQL SELECT query with deterministic ascending sort order
    # --------------------------------------------------------------------------
    paginated_employee_select_query = (
        select(Employee)
        .order_by(Employee.employee_id.asc())
        .offset(database_query_skip_offset)
        .limit(requested_records_per_page)
    )
    database_employee_model_instances = active_database_session.scalars(
        paginated_employee_select_query
    ).all()

    # --------------------------------------------------------------------------
    # Step 5: Serialize database ORM entities into sanitized Pydantic schemas.
    # Note: EmployeeListItemResponse automatically excludes date_of_birth.
    # --------------------------------------------------------------------------
    serialized_employee_list_items = [
        EmployeeListItemResponse.model_validate(database_employee_instance)
        for database_employee_instance in database_employee_model_instances
    ]

    # --------------------------------------------------------------------------
    # Step 6: Construct and return the fully documented pagination response envelope
    # --------------------------------------------------------------------------
    return PaginatedEmployeeResponse(
        items=serialized_employee_list_items,
        total_count=total_employee_records_count,
        page=requested_page_number,
        page_size=requested_records_per_page,
        total_pages=calculated_maximum_page_count,
    )
