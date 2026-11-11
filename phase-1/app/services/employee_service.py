"""
LedgerForge Workforce Management Service.
Module: app.services.employee_service
Purpose: Encapsulates database querying, pagination, search, and lifecycle operations for employees.
"""

from datetime import date
import math
from typing import List, Optional, Tuple
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.employee import Employee
from app.schemas.employee import EmployeeCreate, EmployeeUpdate


def get_employees_paginated(
    database_session: Session,
    page: int = 1,
    page_size: int = 20,
    search_keyword: Optional[str] = None,
    department_id: Optional[str] = None,
) -> Tuple[List[Employee], int, int]:
    """
    Queries a paginated, searchable, and filtered slice of employees.

    Returns:
        Tuple of (employee_records, total_count, total_pages)
    """
    filter_conditions = []

    # Case-insensitive substring search across names and email
    if search_keyword and search_keyword.strip():
        sanitized_keyword = search_keyword.strip()
        search_pattern = f"%{sanitized_keyword}%"
        filter_conditions.append(
            or_(
                Employee.first_name.ilike(search_pattern),
                Employee.last_name.ilike(search_pattern),
                Employee.full_name.ilike(search_pattern),
                Employee.work_email.ilike(search_pattern),
            )
        )

    # Department filter
    if department_id and department_id.strip():
        filter_conditions.append(Employee.department_id == department_id.strip())

    # Count matching records
    count_query = select(func.count(Employee.employee_id))
    if filter_conditions:
        count_query = count_query.where(*filter_conditions)
    total_count: int = database_session.scalar(count_query) or 0

    # Calculate total pages
    total_pages = math.ceil(total_count / page_size) if total_count > 0 else 0

    # Query offset slice
    skip_offset = (page - 1) * page_size
    query = (
        select(Employee)
        .order_by(Employee.employee_id.asc())
        .offset(skip_offset)
        .limit(page_size)
    )
    if filter_conditions:
        query = query.where(*filter_conditions)

    employees = list(database_session.scalars(query).all())
    return employees, total_count, total_pages


def get_employee_by_id(
    database_session: Session,
    employee_id: str,
) -> Optional[Employee]:
    """Retrieves an employee record by primary key."""
    return database_session.get(Employee, employee_id.strip())


def create_employee(
    database_session: Session,
    payload: EmployeeCreate,
) -> Employee:
    """Generates next employee ID and creates a new employee profile."""
    # Find next EMP-XXXX ID
    max_id_query = select(Employee.employee_id).order_by(Employee.employee_id.desc()).limit(1)
    latest_id = database_session.scalar(max_id_query)

    if latest_id and latest_id.startswith("EMP-"):
        next_num = int(latest_id.split("-")[1]) + 1
    else:
        next_num = 1
    new_employee_id = f"EMP-{next_num:04d}"

    employee_data = payload.model_dump()
    if not employee_data.get("full_name"):
        first = employee_data.get("first_name", "").strip()
        last = employee_data.get("last_name", "").strip()
        employee_data["full_name"] = f"{first} {last}".strip()

    new_employee = Employee(
        employee_id=new_employee_id,
        **employee_data,
    )
    database_session.add(new_employee)
    database_session.commit()
    database_session.refresh(new_employee)
    return new_employee


def update_employee(
    database_session: Session,
    employee: Employee,
    payload: EmployeeUpdate,
) -> Employee:
    """Applies partial updates to an employee profile."""
    update_data = payload.model_dump(exclude_unset=True)
    for field_name, new_value in update_data.items():
        setattr(employee, field_name, new_value)

    database_session.commit()
    database_session.refresh(employee)
    return employee


def soft_delete_employee(
    database_session: Session,
    employee: Employee,
    exit_date: Optional[date] = None,
) -> Employee:
    """Performs compliant soft delete setting exit_date and status to Resigned."""
    employee.employment_status = "Resigned"
    employee.exit_date = exit_date or date.today()

    database_session.commit()
    database_session.refresh(employee)
    return employee


def get_employee_team(
    database_session: Session,
    manager_id: str,
) -> List[Employee]:
    """Retrieves direct reporting subordinates for a manager."""
    team_query = (
        select(Employee)
        .where(
            Employee.manager_id == manager_id.strip(),
            Employee.employment_status == "Active",
        )
        .order_by(Employee.employee_id.asc())
    )
    return list(database_session.scalars(team_query).all())
