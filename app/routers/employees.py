"""
Employees API Router.
Provides REST endpoints for querying workforce records with pagination, search, and filtering.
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

employees_router = APIRouter(
    prefix="/employees",
    tags=["Employees"],
)


@employees_router.get(
    "",
    response_model=PaginatedEmployeeResponse,
    status_code=status.HTTP_200_OK,
    summary="List employees with pagination",
    description="Fetches a paginated slice of workforce records. Protects privacy by omitting sensitive fields like date_of_birth.",
)
def list_employees_paginated(
    page: int = Query(
        default=1,
        ge=1,
        description="1-indexed page number to retrieve",
    ),
    page_size: int = Query(
        default=20,
        ge=1,
        le=100,
        description="Number of employee records to return per page (maximum 100)",
    ),
    database_session: Session = Depends(get_database_session),
) -> PaginatedEmployeeResponse:
    """
    Executes a paginated database query against the employees table.
    Calculates total employee count, total pages, and the specific offset slice.
    """
    # 1. Calculate total row count across all active and historical employees
    total_count_query = select(func.count(Employee.employee_id))
    total_employee_records: int = database_session.scalar(total_count_query) or 0

    # 2. Compute total page count using ceiling division
    total_calculated_pages: int = (
        math.ceil(total_employee_records / page_size)
        if total_employee_records > 0
        else 0
    )

    # 3. Compute SQL offset: offset = (page - 1) * page_size
    query_offset: int = (page - 1) * page_size

    # 4. Fetch the target page slice ordered by employee_id ascending
    paginated_employee_query = (
        select(Employee)
        .order_by(Employee.employee_id.asc())
        .offset(query_offset)
        .limit(page_size)
    )
    queried_employee_records = database_session.scalars(paginated_employee_query).all()

    # 5. Serialize into Pydantic models (omits date_of_birth for privacy)
    serialized_employee_items = [
        EmployeeListItemResponse.model_validate(employee_record)
        for employee_record in queried_employee_records
    ]

    return PaginatedEmployeeResponse(
        items=serialized_employee_items,
        total_count=total_employee_records,
        page=page,
        page_size=page_size,
        total_pages=total_calculated_pages,
    )
