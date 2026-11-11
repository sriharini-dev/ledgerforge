from datetime import datetime
from decimal import Decimal
from typing import Optional, List
from pydantic import BaseModel, ConfigDict


class TaxSlabBase(BaseModel):
    financial_year: str = "2024-2025"
    regime: str = "NEW"
    slab_order: int
    from_amount: Decimal
    to_amount: Optional[Decimal] = None
    rate: Decimal
    is_active: bool = True


class TaxSlabCreateSchema(TaxSlabBase):
    pass


class TaxSlabUpdateSchema(BaseModel):
    from_amount: Optional[Decimal] = None
    to_amount: Optional[Decimal] = None
    rate: Optional[Decimal] = None
    is_active: Optional[bool] = None
    slab_order: Optional[int] = None


class TaxSlabResponseSchema(TaxSlabBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TaxParameterUpdateSchema(BaseModel):
    standard_deduction: Optional[Decimal] = None
    rebate_threshold: Optional[Decimal] = None
    cess_rate: Optional[Decimal] = None
    is_active: Optional[bool] = None


class TaxParameterResponseSchema(BaseModel):
    id: int
    financial_year: str
    regime: str
    standard_deduction: Decimal
    rebate_threshold: Decimal
    cess_rate: Decimal
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class StatutoryRateUpdateSchema(BaseModel):
    pf_employee_rate: Optional[Decimal] = None
    pf_employer_rate: Optional[Decimal] = None
    pf_wage_ceiling: Optional[Decimal] = None
    esi_employee_rate: Optional[Decimal] = None
    esi_employer_rate: Optional[Decimal] = None
    esi_wage_limit: Optional[Decimal] = None
    pt_monthly: Optional[Decimal] = None
    pt_gross_threshold: Optional[Decimal] = None
    ot_multiplier: Optional[Decimal] = None
    ot_monthly_cap_hours: Optional[Decimal] = None
    working_hours_per_month: Optional[Decimal] = None
    is_active: Optional[bool] = None


class StatutoryRateResponseSchema(BaseModel):
    id: int
    financial_year: str
    pf_employee_rate: Decimal
    pf_employer_rate: Decimal
    pf_wage_ceiling: Decimal
    esi_employee_rate: Decimal
    esi_employer_rate: Decimal
    esi_wage_limit: Decimal
    pt_monthly: Decimal
    pt_gross_threshold: Decimal
    ot_multiplier: Decimal
    ot_monthly_cap_hours: Decimal
    working_hours_per_month: Decimal
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
