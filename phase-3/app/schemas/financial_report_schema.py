from decimal import Decimal
from datetime import date
from typing import List, Optional
from pydantic import BaseModel, Field


class TrialBalanceLineItemSchema(BaseModel):
    account_code: int
    account_name: str
    account_type: str
    is_group: bool
    debit: Decimal = Field(default=Decimal("0.00"))
    credit: Decimal = Field(default=Decimal("0.00"))


class TrialBalanceReportSchema(BaseModel):
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    total_debit: Decimal
    total_credit: Decimal
    is_balanced: bool
    difference: Decimal
    accounts_count: int
    line_items: List[TrialBalanceLineItemSchema]


class ProfitAndLossItemSchema(BaseModel):
    account_code: int
    account_name: str
    amount: Decimal


class ProfitAndLossReportSchema(BaseModel):
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    total_revenue: Decimal
    total_expenses: Decimal
    net_profit: Decimal
    revenue_items: List[ProfitAndLossItemSchema]
    expense_items: List[ProfitAndLossItemSchema]


class BalanceSheetItemSchema(BaseModel):
    account_code: int
    account_name: str
    amount: Decimal


class BalanceSheetReportSchema(BaseModel):
    as_of_date: Optional[date] = None
    total_assets: Decimal
    total_liabilities: Decimal
    total_equity: Decimal
    current_period_profit: Decimal
    total_liabilities_and_equity: Decimal
    is_balanced: bool
    difference: Decimal
    asset_items: List[BalanceSheetItemSchema]
    liability_items: List[BalanceSheetItemSchema]
    equity_items: List[BalanceSheetItemSchema]
