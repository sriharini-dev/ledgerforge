import pytest
from decimal import Decimal
from app.database import DatabaseSessionFactory
from app.services.spend_report_service import SpendReportService


def test_monthly_totals_match_csv():
    with DatabaseSessionFactory() as session:
        service = SpendReportService(session)
        result = service.reconcile_monthly_totals_with_csv()

        assert result["all_matched"] is True, "Detected monthly mismatch between database and expenses.csv"
        assert result["months_analyzed"] == 18, f"Expected 18 distinct months, got {result['months_analyzed']}"

        for row in result["comparison_table"]:
            assert row["difference"] == Decimal("0.00"), (
                f"Discrepancy in month {row['month']}: CSV={row['csv_total']}, DB={row['db_total']}"
            )
            assert row["status"] == "PASS"


def test_spend_report_by_vendor_and_month():
    with DatabaseSessionFactory() as session:
        service = SpendReportService(session)
        report = service.generate_spend_by_vendor_and_month(target_month="2025-04")

        assert len(report) > 0
        first_row = report[0]
        assert first_row["month"] == "2025-04"
        assert "vendor_id" in first_row
        assert "vendor_name" in first_row
        assert first_row["total_spend"] > Decimal("0.00")
