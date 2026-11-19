from typing import Any, Optional
from datetime import date
from fastapi import APIRouter, Depends, Query, status

from app.core.auth_guard import require_role
from app.core.cache import report_cache
from app.services.financial_report_service import FinancialReportService
from app.schemas.financial_report_schema import (
    TrialBalanceReportSchema,
    ProfitAndLossReportSchema,
    BalanceSheetReportSchema,
)

reports_router = APIRouter(
    prefix="/reports",
    tags=["Core Financial Statements & General Ledger Reports"],
)

@reports_router.get(
    "/trial-balance",
    response_model=TrialBalanceReportSchema,
    summary="Generate Trial Balance Report",
    description="Aggregates debits and credits across all posting accounts for a given date window or full period.",
)
def get_trial_balance(
    start_date: Optional[date] = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: Optional[date] = Query(None, description="End date (YYYY-MM-DD)"),
    current_user: Any = Depends(require_role(["ADMIN", "HR"])),
):
    cache_key = f"tb:{str(start_date)}:{str(end_date)}"
    cached = report_cache.get(cache_key)
    if cached is not None:
        return cached
    service = FinancialReportService()
    result = service.generate_trial_balance(start_date=start_date, end_date=end_date)
    report_cache.set(cache_key, result, ttl_seconds=60)
    return result

@reports_router.get(
    "/profit-and-loss",
    response_model=ProfitAndLossReportSchema,
    summary="Generate Profit and Loss Statement",
    description="Generates Revenue, Expenses, and Net Profit, strictly excluding parent/group accounts to prevent double-counting.",
)
def get_profit_and_loss(
    start_date: Optional[date] = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: Optional[date] = Query(None, description="End date (YYYY-MM-DD)"),
    current_user: Any = Depends(require_role(["ADMIN", "HR"])),
):
    cache_key = f"pnl:{str(start_date)}:{str(end_date)}"
    cached = report_cache.get(cache_key)
    if cached is not None:
        return cached
    service = FinancialReportService()
    result = service.generate_profit_and_loss(start_date=start_date, end_date=end_date)
    report_cache.set(cache_key, result, ttl_seconds=60)
    return result

@reports_router.get(
    "/balance-sheet",
    response_model=BalanceSheetReportSchema,
    summary="Generate Balance Sheet",
    description="Generates the Statement of Financial Position and verifies: Assets = Liabilities + Equity + Current Profit.",
)
def get_balance_sheet(
    as_of_date: Optional[date] = Query(None, description="Effective as of date (YYYY-MM-DD)"),
    current_user: Any = Depends(require_role(["ADMIN", "HR"])),
):
    cache_key = f"bs:{str(as_of_date)}"
    cached = report_cache.get(cache_key)
    if cached is not None:
        return cached
    service = FinancialReportService()
    result = service.generate_balance_sheet(as_of_date=as_of_date)
    report_cache.set(cache_key, result, ttl_seconds=60)
    return result
