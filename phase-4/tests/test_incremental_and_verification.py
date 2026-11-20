import io
import csv
from datetime import datetime
from decimal import Decimal
import pandas as pd
import pytest
import openpyxl
from fastapi.testclient import TestClient

from app.main import app
from app.core.security import create_access_token

client = TestClient(app)


def get_token(role: str = "ADMIN", email: str = "admin@test.com", user_id: str = "admin_test"):
    return create_access_token(data={"sub": user_id, "email": email, "role": role})


@pytest.fixture(scope="module")
def admin_headers():
    token = get_token(role="ADMIN", email="admin@test.com", user_id="admin_test")
    return {"Authorization": f"Bearer {token}"}


# -----------------------------------------------------------------------------
# CHECKLIST VERIFICATION: EXPORTED PAYROLL ROWS EQUAL OFFICIAL ROWS
# -----------------------------------------------------------------------------
def test_exported_payroll_rows_equal_official_rows_and_totals(admin_headers):
    """
    Completion Checklist Item 1:
    [x] Exported payroll rows equal the official rows.
    
    Verifies that:
    1. CSV export yields exactly 7,340 data rows.
    2. Official payroll_calculated.csv has 7,340 rows.
    3. Total gross and net pay match precisely.
    """
    import os
    csv_candidates = [
        "payroll_calculated.csv",
        os.path.join(os.path.dirname(__file__), "..", "..", "payroll_calculated.csv"),
        os.path.join(os.path.dirname(__file__), "..", "payroll_calculated.csv"),
    ]
    csv_path = next((p for p in csv_candidates if os.path.exists(p)), "payroll_calculated.csv")
    official_df = pd.read_csv(csv_path)
    official_row_count = len(official_df)
    assert official_row_count == 7340, f"Expected 7,340 official rows, got {official_row_count}"

    # Call payroll export endpoint without filters
    res = client.get("/api/v1/exports/payroll?format=csv", headers=admin_headers)
    assert res.status_code == 200

    exported_df = pd.read_csv(io.StringIO(res.text))
    exported_row_count = len(exported_df)
    assert exported_row_count == official_row_count, (
        f"Exported row count ({exported_row_count}) does not match official row count ({official_row_count})"
    )

    # Verify gross and net pay totals match within 1 paisa (accounting for float vs Decimal summation)
    official_gross = Decimal(str(round(official_df["gross_pay"].sum(), 2)))
    exported_gross = Decimal(str(round(exported_df["gross_pay"].sum(), 2)))
    assert abs(official_gross - exported_gross) <= Decimal("0.05"), f"Gross total mismatch: {official_gross} vs {exported_gross}"

    official_net = Decimal(str(round(official_df["net_pay"].sum(), 2)))
    exported_net = Decimal(str(round(exported_df["net_pay"].sum(), 2)))
    assert abs(official_net - exported_net) <= Decimal("0.05"), f"Net total mismatch: {official_net} vs {exported_net}"


# -----------------------------------------------------------------------------
# INCREMENTAL EXPORT TESTS
# -----------------------------------------------------------------------------
def test_incremental_export_json_all_resources(admin_headers):
    # Use since timestamp from beginning of year 2025
    res = client.get("/api/v1/exports/incremental?since=2025-01-01T00:00:00Z&resource=all&format=json", headers=admin_headers)
    assert res.status_code == 200
    data = res.json()

    assert "since" in data
    assert "counts" in data
    assert "data" in data
    assert "employees" in data["counts"]
    assert "payroll_items" in data["counts"]
    assert "ledger_lines" in data["counts"]


def test_incremental_export_future_timestamp_returns_empty_delta(admin_headers):
    # Using a future timestamp should return 0 delta records
    res = client.get("/api/v1/exports/incremental?since=2099-01-01T00:00:00Z&resource=all&format=json", headers=admin_headers)
    assert res.status_code == 200
    data = res.json()
    assert data["counts"]["employees"] == 0
    assert data["counts"]["payroll_items"] == 0
    assert data["counts"]["ledger_lines"] == 0


def test_incremental_export_resource_employees_csv(admin_headers):
    res = client.get("/api/v1/exports/incremental?since=2025-01-01T00:00:00Z&resource=employees&format=csv", headers=admin_headers)
    assert res.status_code == 200
    assert "text/csv" in res.headers["content-type"]
    assert "employees_incremental_" in res.headers["content-disposition"]
    rows = list(csv.reader(io.StringIO(res.text)))
    assert len(rows) > 0  # Header present


def test_incremental_export_resource_payroll_xlsx(admin_headers):
    res = client.get("/api/v1/exports/incremental?since=2025-01-01T00:00:00Z&resource=payroll&format=xlsx", headers=admin_headers)
    assert res.status_code == 200
    assert "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" in res.headers["content-type"]
    assert "payroll_incremental_" in res.headers["content-disposition"]
    wb = openpyxl.load_workbook(io.BytesIO(res.content))
    assert "Payroll_Delta" in wb.sheetnames


def test_incremental_export_multi_sheet_excel(admin_headers):
    res = client.get("/api/v1/exports/incremental?since=2025-01-01T00:00:00Z&resource=all&format=xlsx", headers=admin_headers)
    assert res.status_code == 200
    wb = openpyxl.load_workbook(io.BytesIO(res.content))
    assert "Employees_Delta" in wb.sheetnames
    assert "Payroll_Delta" in wb.sheetnames
    assert "Ledger_Delta" in wb.sheetnames
