"""
LedgerForge Workforce Management Router.
Module: app.routers.employees
Purpose: Clean RESTful endpoints delegating business logic to employee_service.
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_database_session
from app.schemas.employee import (
    EmployeeCreate,
    EmployeeDetailResponse,
    EmployeeListItemResponse,
    EmployeeUpdate,
    PaginatedEmployeeResponse,
)
from app.services import employee_service

employees_router = APIRouter(
    prefix="/employees",
    tags=["Employees"],
)


@employees_router.get(
    "",
    response_model=PaginatedEmployeeResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve paginated list of company employees with search and department filter",
)
def list_employees_paginated(
    page: int = Query(default=1, ge=1, description="1-indexed page number"),
    page_size: int = Query(default=20, ge=1, le=100, description="Records per page"),
    search: Optional[str] = Query(default=None, description="Search keyword across name or email"),
    department_id: Optional[str] = Query(default=None, description="Filter by department identifier"),
    active_database_session: Session = Depends(get_database_session),
) -> PaginatedEmployeeResponse:
    employees, total_count, total_pages = employee_service.get_employees_paginated(
        database_session=active_database_session,
        page=page,
        page_size=page_size,
        search_keyword=search,
        department_id=department_id,
    )
    serialized_items = [EmployeeListItemResponse.model_validate(emp) for emp in employees]
    return PaginatedEmployeeResponse(
        items=serialized_items,
        total_count=total_count,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@employees_router.get(
    "/{employee_id}",
    response_model=EmployeeDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve full profile for a single employee",
)
def get_single_employee_profile(
    employee_id: str,
    active_database_session: Session = Depends(get_database_session),
) -> EmployeeDetailResponse:
    employee = employee_service.get_employee_by_id(active_database_session, employee_id)
    if not employee:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Employee profile with ID '{employee_id}' was not found.",
        )
    return EmployeeDetailResponse.model_validate(employee)


@employees_router.post(
    "",
    response_model=EmployeeDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new employee with automatic ID generation",
)
def create_new_employee_profile(
    payload: EmployeeCreate,
    active_database_session: Session = Depends(get_database_session),
) -> EmployeeDetailResponse:
    new_employee = employee_service.create_employee(active_database_session, payload)
    return EmployeeDetailResponse.model_validate(new_employee)


@employees_router.patch(
    "/{employee_id}",
    response_model=EmployeeDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Partially update an existing employee profile",
)
def update_employee_profile(
    employee_id: str,
    payload: EmployeeUpdate,
    active_database_session: Session = Depends(get_database_session),
) -> EmployeeDetailResponse:
    employee = employee_service.get_employee_by_id(active_database_session, employee_id)
    if not employee:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Employee profile with ID '{employee_id}' was not found.",
        )
    updated = employee_service.update_employee(active_database_session, employee, payload)
    return EmployeeDetailResponse.model_validate(updated)


@employees_router.delete(
    "/{employee_id}",
    response_model=EmployeeDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Soft delete an employee profile (marks status Resigned)",
)
def soft_delete_employee_profile(
    employee_id: str,
    active_database_session: Session = Depends(get_database_session),
) -> EmployeeDetailResponse:
    employee = employee_service.get_employee_by_id(active_database_session, employee_id)
    if not employee:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Employee profile with ID '{employee_id}' was not found.",
        )
    deactivated = employee_service.soft_delete_employee(active_database_session, employee)
    return EmployeeDetailResponse.model_validate(deactivated)


@employees_router.get(
    "/{employee_id}/team",
    response_model=List[EmployeeListItemResponse],
    status_code=status.HTTP_200_OK,
    summary="Retrieve direct reporting subordinates working under a manager",
)
def get_manager_team_hierarchy(
    employee_id: str,
    active_database_session: Session = Depends(get_database_session),
) -> List[EmployeeListItemResponse]:
    manager = employee_service.get_employee_by_id(active_database_session, employee_id)
    if not manager:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Manager profile with ID '{employee_id}' was not found.",
        )
    subordinates = employee_service.get_employee_team(active_database_session, employee_id)
    return [EmployeeListItemResponse.model_validate(sub) for sub in subordinates]
