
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

router = APIRouter(prefix="/payslips", tags=["Payslips"])

payslip_service = PayslipService()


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
    if not x_user_id or not x_user_id.strip():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required: Missing 'X-User-Id' header."
        )

    caller_id = x_user_id.strip()
    caller_role = (x_user_role or "employee").strip().lower()

    authorized_admin_roles = {"hr", "admin", "payroll_admin", "super_admin"}
    if caller_role in authorized_admin_roles:
        return True

    if caller_id == employee_id:
        return True

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail=(
            f"Refusal: User '{caller_id}' is not authorized to access "
            f"the payslip of employee '{employee_id}'."
        )
    )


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
    payslip_data = payslip_service.get_payslip_data(employee_id=employee_id, run_id=run_id)
    if not payslip_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Payroll record not found for employee '{employee_id}' in pay run '{run_id}'."
        )

    if format.lower() == "json":
        return payslip_data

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
