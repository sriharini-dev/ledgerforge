from decimal import Decimal
from datetime import date
from typing import List, Optional
from pydantic import BaseModel, Field


class JournalLineInsertionSchema(BaseModel):
    account_code: int = Field(gt=0)
    debit_amount: Decimal = Field(default=Decimal("0.00"), ge=0)
    credit_amount: Decimal = Field(default=Decimal("0.00"), ge=0)
    line_description: Optional[str] = None
    cost_center_department_id: Optional[str] = None


class JournalEntryInsertionSchema(BaseModel):
    entry_date: date
    description: str
    source_type: str
    source_id: Optional[str] = None
    created_by: str = "SYSTEM"
    journal_lines: List[JournalLineInsertionSchema]


class JournalLineReadSchema(BaseModel):
    line_id: str
    entry_id: str
    line_number: int
    account_code: int
    debit_amount: Decimal
    credit_amount: Decimal
    line_description: Optional[str] = None
    cost_center_department_id: Optional[str] = None


class JournalEntryReadSchema(BaseModel):
    entry_id: str
    entry_date: date
    posting_period: str
    financial_year: str
    description: str
    source_type: str
    source_id: Optional[str] = None
    status: str
    total_debit_amount: Decimal
    total_credit_amount: Decimal
    reversal_of_source_id: Optional[str] = None
    created_by: str
    created_at: str
    journal_lines: List[JournalLineReadSchema] = []


class AccountBalanceQuerySchema(BaseModel):
    account_code: int
    account_name: str
    account_type: str
    normal_balance: str
    as_of_date: date
    total_debit_amount: Decimal
    total_credit_amount: Decimal
    net_account_balance: Decimal
