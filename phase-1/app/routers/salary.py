"""
FastAPI Router for Employee Salary and Compensation Management.
Task 5_05: Endpoints for current salary structure, historical revisions, and revision submission.
"""

from datetime import date
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_database_session
from app.models.employee import Employee
from app.models.salary_revision import SalaryRevision
from app.schemas.salary import (
    EmployeeSalaryStructureResponse,
    SalaryRevisionCreateRequest,
    SalaryRevisionHistoryItemResponse,
)
from app.services.salary_service import (
    calculate_structure_summary,
    get_structure,
    revise_salary,
)

salary_router = APIRouter(
    prefix="/employees",
    tags=["Salary & Compensation"],
)


@salary_router.get(
    "/{employee_id}/salary/current",
    response_model=EmployeeSalaryStructureResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve current or effective-dated salary structure for an employee",
    description=(
        "Returns the active breakdown of earnings, deductions, net pay, and individual "
        "salary components as of today's date or an optional 'as_of_date' query parameter."
    ),
)
def get_employee_current_salary(
    employee_id: str,
    as_of_date: Optional[date] = Query(
        default=None,
        description="Optional query date to retrieve effective structure (defaults to current system date).",
    ),
    database_session: Session = Depends(get_database_session),
) -> EmployeeSalaryStructureResponse:
    target_date: date = as_of_date or date.today()

    employee = database_session.get(Employee, employee_id)
    if not employee:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Employee '{employee_id}' was not found in company records.",
        )

    active_structures = get_structure(
        employee_id=employee_id,
        as_of_date=target_date,
        database_session=database_session,
    )

    summary_data = calculate_structure_summary(active_structures)

    return EmployeeSalaryStructureResponse(
        employee_id=employee_id,
        as_of_date=target_date,
        monthly_earnings=summary_data["monthly_earnings"],
        monthly_deductions=summary_data["monthly_deductions"],
        monthly_employer_contributions=summary_data["monthly_employer_contributions"],
        monthly_net_take_home=summary_data["monthly_net_take_home"],
        annual_gross_fixed=summary_data["annual_gross_fixed"],
        components=summary_data["components"],
    )


@salary_router.get(
    "/{employee_id}/salary/history",
    response_model=List[SalaryRevisionHistoryItemResponse],
    status_code=status.HTTP_200_OK,
    summary="Retrieve historical salary revision chronology for an employee",
    description="Returns chronological salary revision records showing promotions, annual increments, and compensation milestones.",
)
def get_employee_salary_history(
    employee_id: str,
    database_session: Session = Depends(get_database_session),
) -> List[SalaryRevisionHistoryItemResponse]:
    employee = database_session.get(Employee, employee_id)
    if not employee:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Employee '{employee_id}' was not found in company records.",
        )

    history_query = (
        select(SalaryRevision)
        .where(SalaryRevision.employee_id == employee_id)
        .order_by(SalaryRevision.effective_from.asc())
    )
    revisions = database_session.scalars(history_query).all()

    return [SalaryRevisionHistoryItemResponse.model_validate(rev) for rev in revisions]


@salary_router.post(
    "/{employee_id}/salary/revise",
    status_code=status.HTTP_201_CREATED,
    summary="Execute a formal salary revision (closes old structure and activates new)",
    description=(
        "Applies a new annual fixed compensation packages, terminates previous active structures "
        "one day prior to effective date, and records the revision audit trail."
    ),
)
def post_salary_revision(
    employee_id: str,
    payload: SalaryRevisionCreateRequest,
    database_session: Session = Depends(get_database_session),
):
    employee = database_session.get(Employee, employee_id)
    if not employee:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Employee '{employee_id}' was not found in company records.",
        )

    try:
        revision_result = revise_salary(
            employee_id=employee_id,
            new_annual_fixed=payload.new_annual_fixed,
            effective_from=payload.effective_from,
            revision_reason=payload.revision_reason,
            database_session=database_session,
            approved_by=payload.approved_by,
            role_id_after=payload.role_id_after,
        )
        database_session.commit()
        return revision_result
    except Exception as exc:
        database_session.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to execute salary revision: {str(exc)}",
        )
