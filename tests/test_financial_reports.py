"""
Unit & Integration Tests for Core Financial Statements (LF-15: Step 5)
======================================================================
Verifies:
1. Trial Balance has 0 mismatches and total debits equal total credits.
2. Profit and Loss statement revenue, expenses, and profit match official headline figures.
3. Balance Sheet balances with zero variance (Assets = Liabilities + Equity + Current Profit).
4. Role-Based Access Control: Regular employees cannot view executive financial statements (403 Forbidden).
"""

from decimal import Decimal
import pytest
from starlette.testclient import TestClient

from app.main import app
from app.services.financial_report_service import FinancialReportService

client = TestClient(app)

OFFICIAL_REVENUE = Decimal("1260930052.00")
OFFICIAL_EXPENSES = Decimal("1036246464.42")
OFFICIAL_PROFIT = Decimal("224683587.58")


def get_auth_token(email: str, password: str) -> str:
    response = client.post("/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, f"Login failed for {email}: {response.text}"
    return response.json()["access_token"]


@pytest.fixture(scope="module")
def admin_headers():
    token = get_auth_token("admin@ledgerforge.io", "AdminPassword@123")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="module")
def employee_headers():
    token = get_auth_token("employee1@ledgerforge.io", "EmployeePassword@123")
    return {"Authorization": f"Bearer {token}"}


def test_trial_balance_api_and_balance(admin_headers):
    """Completion Checklist: Trial balance has 0 mismatches and total debits equal total credits."""
    response = client.get("/reports/trial-balance", headers=admin_headers)
    assert response.status_code == 200, response.text
    data = response.json()

    assert data["is_balanced"] is True
    assert Decimal(str(data["difference"])) == Decimal("0.00")
    assert Decimal(str(data["total_debit"])) == Decimal(str(data["total_credit"]))
    assert data["accounts_count"] == 40

    # Service-level check
    service = FinancialReportService()
    report = service.generate_trial_balance()
    assert report.is_balanced is True
    assert report.difference == Decimal("0.00")


def test_profit_and_loss_api_totals_equal_official(admin_headers):
    """Completion Checklist: Revenue, expenses and profit equal the official figures."""
    response = client.get("/reports/profit-and-loss", headers=admin_headers)
    assert response.status_code == 200, response.text
    data = response.json()

    api_revenue = Decimal(str(data["total_revenue"]))
    api_expenses = Decimal(str(data["total_expenses"]))
    api_profit = Decimal(str(data["net_profit"]))

    assert abs(api_revenue - OFFICIAL_REVENUE) <= Decimal("0.01")
    assert abs(api_expenses - OFFICIAL_EXPENSES) <= Decimal("0.01")
    assert abs(api_profit - OFFICIAL_PROFIT) <= Decimal("0.01")

    # Formula check: Profit = Revenue - Expenses
    assert (api_revenue - api_expenses) == api_profit


def test_balance_sheet_api_and_master_equation(admin_headers):
    """Completion Checklist: Balance sheet balances (Assets = Liabilities + Equity + current profit)."""
    response = client.get("/reports/balance-sheet", headers=admin_headers)
    assert response.status_code == 200, response.text
    data = response.json()

    total_assets = Decimal(str(data["total_assets"]))
    total_liabilities = Decimal(str(data["total_liabilities"]))
    total_equity = Decimal(str(data["total_equity"]))
    current_profit = Decimal(str(data["current_period_profit"]))
    total_liab_and_equity = Decimal(str(data["total_liabilities_and_equity"]))

    assert data["is_balanced"] is True
    assert Decimal(str(data["difference"])) == Decimal("0.00")
    assert total_assets == total_liab_and_equity
    assert (total_liabilities + total_equity + current_profit) == total_assets


def test_financial_reports_rbac_employee_forbidden(employee_headers):
    """Security Checklist: Normal employees receive 403 Forbidden on executive financial statements."""
    for endpoint in ["/reports/trial-balance", "/reports/profit-and-loss", "/reports/balance-sheet"]:
        response = client.get(endpoint, headers=employee_headers)
        assert response.status_code == 403, f"Expected 403 Forbidden for {endpoint}, got {response.status_code}"
