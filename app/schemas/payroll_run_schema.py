from decimal import Decimal
from datetime import date, datetime
from typing import Optional, List
from pydantic import BaseModel, Field


class PayrollRunApproveRequestSchema(BaseModel):
    approver_id: str = Field(default="MGR-0099", json_schema_extra={"example": "MGR-0099"})
    idempotency_key: Optional[str] = Field(default=None, json_schema_extra={"example": "payroll:2025-04:custom-key"})


class PayrollRunReverseRequestSchema(BaseModel):
    reversal_reason: str = Field(..., json_schema_extra={"example": "Audit correction for tax revision"})
    operator_id: str = Field(default="AUDITOR-01", json_schema_extra={"example": "AUDITOR-01"})


class PayrollRunResponseSchema(BaseModel):
    run_id: str
    period_start: date
    period_end: date
    pay_date: Optional[date]
    employees_paid: int
    total_gross: Decimal
    total_deductions: Decimal
    total_net: Decimal
    total_employer_contributions: Decimal
    total_employer_cost: Decimal
    status: str
    run_by: Optional[str]
    approved_by: Optional[str]
    journal_entry_id: Optional[str]
    idempotency_key: Optional[str]
    created_at: datetime
    approved_at: Optional[datetime]

    class Config:
        from_attributes = True
