"""
================================================================================
LEDGERFORGE PAYROLL SYSTEM — TASK 8: DOCUMENT & PAYSLIP ENGINE
================================================================================
Module: payslips.py (FastAPI Router)
Author: Sriharini
Description:
    Exposes endpoints for viewing structured payslip data and downloading
    A4 PDF documents with strict role-based and ownership-based authorization.

Endpoints:
    GET /payslips/{employee_id}/{run_id}
        - format="json": Returns clean structured compensation figures.
        - format="pdf" : Downloads the printable, executive PDF document.

Security Rules (Ownership Access Control):
    1. Authenticated Identity: Caller MUST present their employee ID via X-User-Id header.
       Failure to do so raises HTTP 401 Unauthorized.
    2. Global Roles: Users with role 'hr', 'admin', 'payroll_admin', or 'super_admin'
       are granted unrestricted access to any employee's payslip.
    3. Self-Access: Standard employees are strictly restricted to their OWN payslip
       (caller ID must match the path parameter employee_id).
    4. Stranger Refusal: Any unauthorized stranger attempting to query another
       employee's payslip is REFUSED immediately with HTTP 403 Forbidden.
================================================================================
"""

from pathlib import Path
from typing import Optional, Dict, Any

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
    Header,
    Response,
    Query,
)

from app.services.payslip_service import PayslipService

# Initialize Router with consistent prefix and tags
router = APIRouter(prefix="/payslips", tags=["Payslips"])

# Singleton service instance
payslip_service = PayslipService()


# ==============================================================================
# Security & Ownership Verification Dependency (Task 8 Ownership Guard)
# ==============================================================================
def verify_payslip_access(
    employee_id: str,
    x_user_id: Optional[str] = Header(
        None,
        alias="X-User-Id",
        description="Authenticated Caller Employee ID (e.g., 'EMP-0002')"
    ),
    x_user_role: Optional[str] = Header(
        "employee",
        alias="X-User-Role",
        description="Role assigned to the caller (e.g., 'employee', 'hr', 'admin')"
    )
) -> bool:
    """
    Dependency verifying that the caller has legitimate authority to inspect
    the requested employee's salary and deduction records.

    Raises:
    -------
    HTTPException(401): If no caller identity header was provided.
    HTTPException(403): If the caller is an unauthorized stranger.
    """
    # --------------------------------------------------------------------------
    # Check 1: Authentication Requirement
    # --------------------------------------------------------------------------
    if not x_user_id or not x_user_id.strip():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required: Missing 'X-User-Id' header."
        )

    caller_id = x_user_id.strip()
    caller_role = (x_user_role or "employee").strip().lower()

    # --------------------------------------------------------------------------
    # Check 2: Elevated Administrative Privileges (HR / Admin)
    # --------------------------------------------------------------------------
    authorized_admin_roles = {"hr", "admin", "payroll_admin", "super_admin"}
    if caller_role in authorized_admin_roles:
        return True

    # --------------------------------------------------------------------------
    # Check 3: Individual Employee Ownership Check (Self-Access)
    # --------------------------------------------------------------------------
    if caller_id == employee_id:
        return True

    # --------------------------------------------------------------------------
    # Check 4: Unauthorized Stranger Access Detected -> REFUSE ACCESS
    # --------------------------------------------------------------------------
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail=(
            f"Refusal: User '{caller_id}' is not authorized to access "
            f"the payslip of employee '{employee_id}'."
        )
    )


# ==============================================================================
# API Endpoint: GET /payslips/{employee_id}/{run_id}
# ==============================================================================
@router.get(
    "/{employee_id}/{run_id}",
    summary="Retrieve Employee Payslip (Data or PDF)",
    description=(
        "Fetches official payslip data from the calculation engine or returns "
        "a downloadable PDF. Enforces strict ownership verification."
    )
)
def get_payslip(
    employee_id: str,
    run_id: str,
    format: str = Query(
        "json",
        description="Desired representation: 'json' for data payload, 'pdf' for downloadable document"
    ),
    is_authorized: bool = Depends(verify_payslip_access)
):
    """
    Handle payslip retrieval requests with strict ownership validation.
    """
    # --------------------------------------------------------------------------
    # Step 1: Query Calculation Engine Figures
    # --------------------------------------------------------------------------
    payslip_data = payslip_service.get_payslip_data(employee_id=employee_id, run_id=run_id)
    if not payslip_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Payroll record not found for employee '{employee_id}' in pay run '{run_id}'."
        )

    # --------------------------------------------------------------------------
    # Step 2: Return JSON Format (API Consumer / Mobile App)
    # --------------------------------------------------------------------------
    if format.lower() == "json":
        return payslip_data

    # --------------------------------------------------------------------------
    # Step 3: Render and Return Printable PDF Stream
    # --------------------------------------------------------------------------
    pdf_bytes = payslip_service.generate_pdf(payslip_data)
    pdf_filename = f"payslip_{employee_id}_{run_id}.pdf"

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename={pdf_filename}",
            "Cache-Control": "no-store, no-cache, must-revalidate",
            "Pragma": "no-cache"
        }
    )
