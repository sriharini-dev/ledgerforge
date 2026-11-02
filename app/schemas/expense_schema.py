from decimal import Decimal
from datetime import date
from typing import Optional
from pydantic import BaseModel, Field


class ExpenseSubmissionSchema(BaseModel):
    expense_id: Optional[str] = Field(default=None, json_schema_extra={"example": "EXP-TEST-001"})
    vendor_id: str = Field(..., json_schema_extra={"example": "V-001"})
    expense_date: date = Field(..., json_schema_extra={"example": "2025-04-01"})
    due_date: date = Field(..., json_schema_extra={"example": "2025-04-15"})
    bill_reference: str = Field(..., json_schema_extra={"example": "BILL-REF-101"})
    category_account: int = Field(default=5101, json_schema_extra={"example": 5101})
    amount_excl_gst: Decimal = Field(..., gt=0, json_schema_extra={"example": "10000.00"})
    gst_rate_percent: Decimal = Field(default=Decimal("18.00"), ge=0, json_schema_extra={"example": "18.00"})
    submitted_by: str = Field(..., json_schema_extra={"example": "EMP-0148"})
    description: Optional[str] = Field(default=None, json_schema_extra={"example": "Office Supplies"})
    department_id: Optional[str] = Field(default="D09", json_schema_extra={"example": "D09"})


class ExpenseApprovalSchema(BaseModel):
    approver_employee_id: str = Field(..., json_schema_extra={"example": "EMP-0121"})


class ExpensePaymentSchema(BaseModel):
    payment_date: date = Field(..., json_schema_extra={"example": "2025-04-10"})
    payment_mode: str = Field(default="NEFT", json_schema_extra={"example": "NEFT"})


class DuplicateCheckSchema(BaseModel):
    vendor_id: str = Field(..., json_schema_extra={"example": "V-002"})
    bill_reference: str = Field(..., json_schema_extra={"example": "BILL-2504-9791"})
    total_amount: Decimal = Field(..., json_schema_extra={"example": "83367.00"})
    expense_date: date = Field(..., json_schema_extra={"example": "2025-04-01"})
