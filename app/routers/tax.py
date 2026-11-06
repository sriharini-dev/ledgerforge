from typing import Any, List, Optional
from datetime import datetime
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_database_session
from app.core.auth_guard import require_role
from app.models.tax_slabs import TaxSlab
from app.models.tax_parameters import TaxParameter
from app.models.statutory_rates import StatutoryRate
from app.models.payroll_run import PayrollRun, PayrollItem
from app.schemas.tax_schema import (
    TaxSlabResponseSchema,
    TaxSlabCreateSchema,
    TaxSlabUpdateSchema,
    TaxParameterResponseSchema,
    TaxParameterUpdateSchema,
    StatutoryRateResponseSchema,
    StatutoryRateUpdateSchema,
)
from app.services.payroll_engine import (
    load_tax_configuration,
    load_statutory_parameters,
    calculate_tds,
    round_money,
)

tax_router = APIRouter(prefix="/tax", tags=["Tax Law & Statutory Configuration"])


# ==============================================================================
# Tax Slabs Endpoints
# ==============================================================================

@tax_router.get(
    "/slabs",
    response_model=List[TaxSlabResponseSchema],
    summary="List All Configured Tax Slabs",
)
def list_tax_slabs(
    financial_year: str = "2024-2025",
    regime: str = "NEW",
    session: Session = Depends(get_database_session),
    current_user: Any = Depends(require_role(["ADMIN", "HR"])),
):
    slabs = (
        session.query(TaxSlab)
        .filter(TaxSlab.financial_year == financial_year, TaxSlab.regime == regime)
        .order_by(TaxSlab.slab_order)
        .all()
    )
    return slabs


@tax_router.get(
    "/slabs/{slab_id}",
    response_model=TaxSlabResponseSchema,
    summary="Get Single Tax Slab by ID",
)
def get_tax_slab(
    slab_id: int,
    session: Session = Depends(get_database_session),
    current_user: Any = Depends(require_role(["ADMIN", "HR"])),
):
    slab = session.query(TaxSlab).filter(TaxSlab.id == slab_id).first()
    if not slab:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Tax slab with ID {slab_id} not found."
        )
    return slab


@tax_router.put(
    "/slabs/{slab_id}",
    response_model=TaxSlabResponseSchema,
    summary="Update Tax Slab (Admin Only)",
)
def update_tax_slab(
    slab_id: int,
    payload: TaxSlabUpdateSchema,
    session: Session = Depends(get_database_session),
    current_user: Any = Depends(require_role(["ADMIN"])),
):
    slab = session.query(TaxSlab).filter(TaxSlab.id == slab_id).first()
    if not slab:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Tax slab with ID {slab_id} not found."
        )

    if payload.from_amount is not None:
        slab.from_amount = payload.from_amount
    if payload.to_amount is not None:
        slab.to_amount = payload.to_amount
    if payload.rate is not None:
        slab.rate = payload.rate
    if payload.is_active is not None:
        slab.is_active = payload.is_active
    if payload.slab_order is not None:
        slab.slab_order = payload.slab_order

    slab.updated_at = datetime.utcnow()
    session.commit()
    session.refresh(slab)
    return slab


@tax_router.post(
    "/slabs",
    response_model=TaxSlabResponseSchema,
    status_code=status.HTTP_201_CREATED,
    summary="Create New Tax Slab (Admin Only)",
)
def create_tax_slab(
    payload: TaxSlabCreateSchema,
    session: Session = Depends(get_database_session),
    current_user: Any = Depends(require_role(["ADMIN"])),
):
    slab = TaxSlab(
        financial_year=payload.financial_year,
        regime=payload.regime,
        slab_order=payload.slab_order,
        from_amount=payload.from_amount,
        to_amount=payload.to_amount,
        rate=payload.rate,
        is_active=payload.is_active,
    )
    session.add(slab)
    session.commit()
    session.refresh(slab)
    return slab


# ==============================================================================
# Tax Parameters Endpoints
# ==============================================================================

@tax_router.get(
    "/parameters",
    response_model=List[TaxParameterResponseSchema],
    summary="List Tax Parameters (Admin/HR)",
)
def list_tax_parameters(
    financial_year: str = "2024-2025",
    regime: str = "NEW",
    session: Session = Depends(get_database_session),
    current_user: Any = Depends(require_role(["ADMIN", "HR"])),
):
    params = (
        session.query(TaxParameter)
        .filter(TaxParameter.financial_year == financial_year, TaxParameter.regime == regime)
        .all()
    )
    return params


@tax_router.put(
    "/parameters/{param_id}",
    response_model=TaxParameterResponseSchema,
    summary="Update Tax Parameter (Admin Only)",
)
def update_tax_parameter(
    param_id: int,
    payload: TaxParameterUpdateSchema,
    session: Session = Depends(get_database_session),
    current_user: Any = Depends(require_role(["ADMIN"])),
):
    param = session.query(TaxParameter).filter(TaxParameter.id == param_id).first()
    if not param:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Tax parameter with ID {param_id} not found."
        )

    if payload.standard_deduction is not None:
        param.standard_deduction = payload.standard_deduction
    if payload.rebate_threshold is not None:
        param.rebate_threshold = payload.rebate_threshold
    if payload.cess_rate is not None:
        param.cess_rate = payload.cess_rate
    if payload.is_active is not None:
        param.is_active = payload.is_active

    param.updated_at = datetime.utcnow()
    session.commit()
    session.refresh(param)
    return param


# ==============================================================================
# Statutory Rates Endpoints
# ==============================================================================

@tax_router.get(
    "/statutory-rates",
    response_model=List[StatutoryRateResponseSchema],
    summary="List Statutory Rates (Admin/HR)",
)
def list_statutory_rates(
    financial_year: str = "2024-2025",
    session: Session = Depends(get_database_session),
    current_user: Any = Depends(require_role(["ADMIN", "HR"])),
):
    rates = (
        session.query(StatutoryRate)
        .filter(StatutoryRate.financial_year == financial_year)
        .all()
    )
    return rates


@tax_router.put(
    "/statutory-rates/{rate_id}",
    response_model=StatutoryRateResponseSchema,
    summary="Update Statutory Rate (Admin Only)",
)
def update_statutory_rate(
    rate_id: int,
    payload: StatutoryRateUpdateSchema,
    session: Session = Depends(get_database_session),
    current_user: Any = Depends(require_role(["ADMIN"])),
):
    rate = session.query(StatutoryRate).filter(StatutoryRate.id == rate_id).first()
    if not rate:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Statutory rate record with ID {rate_id} not found."
        )

    for field, val in payload.model_dump(exclude_unset=True).items():
        setattr(rate, field, val)

    rate.updated_at = datetime.utcnow()
    session.commit()
    session.refresh(rate)
    return rate


# ==============================================================================
# Payroll Rerun with Dynamic Tax Rules Endpoint
# ==============================================================================

@tax_router.post(
    "/recalculate-month/{payroll_month}",
    summary="Rerun Tax & Deductions for an Open Payroll Month (Admin/HR Only)",
)
def recalculate_payroll_month(
    payroll_month: str,
    session: Session = Depends(get_database_session),
    current_user: Any = Depends(require_role(["ADMIN", "HR"])),
):
    """
    Reruns tax calculations for an open/draft payroll run using current active
    tax parameters and slabs from the database.
    Past closed/finalized months (APPROVED or PAID) are strictly protected.
    """
    run_id = f"PR-{payroll_month}"
    run = session.query(PayrollRun).filter(PayrollRun.run_id == run_id).first()
    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Payroll run '{run_id}' not found."
        )

    # Immutability check: Past finalized runs cannot be altered
    if run.status in ["APPROVED", "PAID"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot recalculate finalized run '{run_id}'. Status is '{run.status}'. Past months are immutable."
        )

    # Load active database tax configuration
    tax_config = load_tax_configuration(session)

    items = session.query(PayrollItem).filter(PayrollItem.run_id == run_id).all()
    if not items:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"No payroll items found for run '{run_id}'."
        )

    sum_deductions = Decimal("0.00")
    sum_net = Decimal("0.00")
    sum_tds = Decimal("0.00")

    for item in items:
        new_tds = calculate_tds(
            monthly_fixed_gross=item.monthly_fixed_gross,
            earned_fixed_pay=item.earned_fixed_pay,
            variable_pay=item.variable_pay,
            tax_config=tax_config,
        )
        item.tds = new_tds
        item.total_deductions = item.pf_employee + item.esi_employee + item.professional_tax + new_tds + item.other_deductions
        item.net_pay = item.gross_pay - item.total_deductions

        sum_deductions += item.total_deductions
        sum_net += item.net_pay
        sum_tds += new_tds

    run.total_deductions = sum_deductions
    run.total_net = sum_net
    run.calculation_version = "payroll-engine-1.0-configurable"

    session.commit()

    return {
        "status": "success",
        "run_id": run_id,
        "payroll_month": payroll_month,
        "recalculated_items": len(items),
        "total_tds": str(sum_tds),
        "total_deductions": str(sum_deductions),
        "total_net": str(sum_net),
    }
