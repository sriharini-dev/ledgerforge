"""
FastAPI Router for Attendance and Monthly Summary Endpoints.
Phase 2 - Task 6: Time & Attendance APIs.
"""

from datetime import date
from typing import Any, Dict, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_database_session
from app.services.attendance_service import (
    monthly_summary,
    EmployeeNotFoundError,
    InvalidMonthFormatError,
)

attendance_router = APIRouter(prefix="/employees", tags=["Attendance"])


@attendance_router.get("/{employee_id}/attendance/summary")
def get_monthly_attendance_summary(
    employee_id: str,
    month: str = Query(
        ...,
        description="Target calendar month in 'YYYY-MM' format (e.g. '2025-04')",
        examples=["2025-04"],
    ),
    database_session: Session = Depends(get_database_session),
) -> Dict[str, Any]:
    """
    Retrieves the monthly attendance and payroll summary for a specific employee.
    Includes days present, WFH, absent, late count, overtime hours, and missing checkouts.
    """
    try:
        summary_result = monthly_summary(
            employee_id=employee_id,
            month=month,
            database_session=database_session,
        )
        return summary_result
    except EmployeeNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        )
    except InvalidMonthFormatError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        )
