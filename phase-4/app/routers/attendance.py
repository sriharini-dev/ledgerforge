from datetime import date
from typing import Any, Dict, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_database_session
from app.models.attendance import Attendance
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

@attendance_router.get("/{employee_id}/attendance/records")
def get_paginated_attendance_records(
    employee_id: str,
    page: int = Query(default=1, ge=1, description="Page number"),
    page_size: int = Query(default=30, ge=1, le=100, description="Items per page"),
    database_session: Session = Depends(get_database_session),
) -> Dict[str, Any]:
    offset = (page - 1) * page_size
    query = database_session.query(Attendance).filter(Attendance.employee_id == employee_id)
    total_count = query.count()
    records = query.order_by(Attendance.attendance_date.desc()).offset(offset).limit(page_size).all()
    items = []
    for a in records:
        items.append({
            "attendance_id": a.attendance_id,
            "employee_id": a.employee_id,
            "attendance_date": str(a.attendance_date),
            "check_in": str(a.check_in) if a.check_in else None,
            "check_out": str(a.check_out) if a.check_out else None,
            "status": a.status,
            "total_hours": float(a.total_hours) if a.total_hours else 0.0,
        })
    total_pages = (total_count + page_size - 1) // page_size if total_count > 0 else 1
    return {
        "items": items,
        "total_count": total_count,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
    }
