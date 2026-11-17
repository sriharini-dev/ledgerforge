
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import List, Dict, Any, Optional
from collections import defaultdict
import csv
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.expense import Expense
from app.models.vendor import Vendor

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
CANONICAL_DATA_DIRECTORY = Path(r"D:\growmar\Python Developer-20261020T070723Z-1-001\Python Developer\03_Data\csv")
FALLBACK_DATA_DIRECTORY = PROJECT_ROOT / "data" / "csv"
TWO_DECIMAL_PLACES = Decimal("0.01")

class SpendReportService:

    def __init__(
        self,
        database_session: Session,
        canonical_csv_path: Optional[Path] = None
    ):
        self.database_session = database_session
        if canonical_csv_path and Path(canonical_csv_path).exists():
            self.canonical_csv_path = Path(canonical_csv_path)
        elif (CANONICAL_DATA_DIRECTORY / "expenses.csv").exists():
            self.canonical_csv_path = CANONICAL_DATA_DIRECTORY / "expenses.csv"
        else:
            self.canonical_csv_path = FALLBACK_DATA_DIRECTORY / "expenses.csv"

    @staticmethod
    def _quantize(val: Any) -> Decimal:
        if val is None:
            return Decimal("0.00")
        if not isinstance(val, Decimal):
            val = Decimal(str(val))
        return val.quantize(TWO_DECIMAL_PLACES, rounding=ROUND_HALF_UP)

    def generate_spend_by_vendor_and_month(
        self,
        target_month: Optional[str] = None,
        target_vendor_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        query = (
            self.database_session.query(
                Expense.vendor_id,
                Vendor.vendor_name,
                Expense.expense_date,
                Expense.amount_excl_gst,
                Expense.gst_amount,
                Expense.total_amount,
            )
            .join(Vendor, Expense.vendor_id == Vendor.vendor_id)
        )

        records = query.all()

        aggregated = defaultdict(lambda: {
            "bill_count": 0,
            "amount_excl_gst": Decimal("0.00"),
            "gst_amount": Decimal("0.00"),
            "total_amount": Decimal("0.00"),
        })

        for row in records:
            month = str(row.expense_date)[:7]
            if target_month and month != target_month:
                continue
            if target_vendor_id and row.vendor_id != target_vendor_id:
                continue

            key = (month, row.vendor_id, row.vendor_name)
            aggregated[key]["bill_count"] += 1
            aggregated[key]["amount_excl_gst"] += self._quantize(row.amount_excl_gst)
            aggregated[key]["gst_amount"] += self._quantize(row.gst_amount)
            aggregated[key]["total_amount"] += self._quantize(row.total_amount)

        report_rows = []
        for (month, vendor_id, vendor_name), data in sorted(aggregated.items()):
            report_rows.append({
                "month": month,
                "vendor_id": vendor_id,
                "vendor_name": vendor_name,
                "bill_count": data["bill_count"],
                "amount_excl_gst": self._quantize(data["amount_excl_gst"]),
                "gst_amount": self._quantize(data["gst_amount"]),
                "total_spend": self._quantize(data["total_amount"]),
            })

        return report_rows

    def reconcile_monthly_totals_with_csv(self) -> Dict[str, Any]:
        csv_monthly_sums = defaultdict(Decimal)
        csv_row_counts = defaultdict(int)

        if not self.canonical_csv_path.exists():
            raise FileNotFoundError(f"Missing canonical CSV at {self.canonical_csv_path}")

        with open(self.canonical_csv_path, mode="r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                month = row["expense_date"][:7]
                csv_monthly_sums[month] += self._quantize(row["total_amount"])
                csv_row_counts[month] += 1

        db_monthly_sums = defaultdict(Decimal)
        db_row_counts = defaultdict(int)

        all_expenses = self.database_session.query(Expense).all()
        for exp in all_expenses:
            month = str(exp.expense_date)[:7]
            db_monthly_sums[month] += self._quantize(exp.total_amount)
            db_row_counts[month] += 1

        all_months = sorted(set(csv_monthly_sums.keys()) | set(db_monthly_sums.keys()))
        comparison_table = []
        all_matched = True

        for month in all_months:
            csv_total = self._quantize(csv_monthly_sums[month])
            db_total = self._quantize(db_monthly_sums[month])
            diff = abs(db_total - csv_total).quantize(TWO_DECIMAL_PLACES)
            is_match = (diff == Decimal("0.00"))

            if not is_match:
                all_matched = False

            comparison_table.append({
                "month": month,
                "csv_count": csv_row_counts[month],
                "db_count": db_row_counts[month],
                "csv_total": csv_total,
                "db_total": db_total,
                "difference": diff,
                "status": "PASS" if is_match else "FAIL",
            })

        return {
            "all_matched": all_matched,
            "months_analyzed": len(all_months),
            "comparison_table": comparison_table,
        }
