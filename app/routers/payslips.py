"""
Payslips API Router (Task 8: LF-08)
===================================
Endpoints:
- GET /payslips/{employee_id}/{run_id}:
    Returns structured JSON figures or downloads the PDF document.
    Enforces strict ownership checks (Stranger Refusal HTTP 403 Forbidden).
"""

from fastapi import APIRouter, Depends, HTTPException, status, Header, Response, Query
from typing import Optional
from pathlib import Path

from app.services.payslip_service import PayslipService

router = APIRouter(prefix="/payslips", tags=["Payslips"])
payslip_service = PayslipService()


# ==============================================================================
# Security & Ownership Verification Dependency (Task 8 Guard)
# ==============================================================================
def verify_payslip_access(
    employee_id: str,
    x_user_id: Optional[str] = Header(None, alias="X-User-Id", description="Authenticated caller ID"),
    x_user_role: Optional[str] = Header("employee", alias="X-User-Role", description="Caller role")
) -> bool:
    """
    STRICT OWNERSHIP ACCESS CONTROL:
    1. Caller must supply authentication identity (X-User-Id). Missing -> 401 Unauthorized.
    2. HR, Payroll Admin, or Super Admin can view any employee's payslip -> 200 OK.
    3. An employee may ONLY view their OWN payslip (x_user_id == employee_id) -> 200 OK.
    4. Stranger Access (e.g. 123 requesting 456) is REFUSED -> HTTP 403 Forbidden.
    """
    if not x_user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required: Missing X-User-Id header."
        )

    caller_id = x_user_id.strip()
    caller_role = (x_user_role or "employee").strip().lower()

    # Rule 1: HR or Payroll Administrators have global permission
    if caller_role in ["hr", "admin", "payroll_admin", "super_admin"]:
        return True

    # Rule 2: Employee viewing their own payslip
    if caller_id == employee_id:
        return True

    # Rule 3: Stranger attempted unauthorized access -> REFUSE!
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail=f"Refusal: User '{caller_id}' is not authorized to access payslip for employee '{employee_id}'."
    )


# ==============================================================================
# Endpoint: GET /payslips/{employee_id}/{run_id}
# ==============================================================================
@router.get("/{employee_id}/{run_id}")
def get_payslip(
    employee_id: str,
    run_id: str,
    format: str = Query("json", description="Output format: 'json' or 'pdf'"),
    authorized: bool = Depends(verify_payslip_access)
):
    """
    Fetch employee payslip for a given pay run.
    Figures are pulled directly from the official calculation engine output.
    """
    payslip_data = payslip_service.get_payslip_data(employee_id=employee_id, run_id=run_id)
    if not payslip_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Payroll record not found for employee '{employee_id}' in pay run '{run_id}'."
        )

    # Return structured data if requested
    if format.lower() == "json":
        return payslip_data

    # Return downloadable PDF
    pdf_bytes = payslip_service.generate_pdf(payslip_data)
    filename = f"payslip_{employee_id}_{run_id}.pdf"
    
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename={filename}"
        }
    )
