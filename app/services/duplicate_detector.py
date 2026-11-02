"""
Duplicate Bill Detector Service (Task 11 Challenge).
Implements fraud and error detection heuristics to spot:
1. Exact duplicates: Same vendor and identical bill reference number.
2. Likely duplicates: Same vendor, identical monetary amount, within a configurable time window (e.g. 30 days).
"""

from decimal import Decimal, ROUND_HALF_UP
from datetime import date, timedelta
from typing import Dict, List, Any, Optional
from sqlalchemy.orm import Session

from app.models.expense import Expense

TWO_DECIMAL_PLACES = Decimal("0.01")


class DuplicateCheckResult:
    """Represents the structured findings of a duplicate bill inspection."""

    def __init__(
        self,
        is_duplicate: bool,
        match_type: str,  # 'EXACT_REFERENCE', 'LIKELY_AMOUNT_DATE', 'NONE'
        matching_expense_id: Optional[str] = None,
        confidence_score: float = 0.0,
        explanation: str = ""
    ):
        self.is_duplicate = is_duplicate
        self.match_type = match_type
        self.matching_expense_id = matching_expense_id
        self.confidence_score = confidence_score
        self.explanation = explanation

    def to_dict(self) -> Dict[str, Any]:
        return {
            "is_duplicate": self.is_duplicate,
            "match_type": self.match_type,
            "matching_expense_id": self.matching_expense_id,
            "confidence_score": self.confidence_score,
            "explanation": self.explanation,
        }

    def __repr__(self) -> str:
        return f"<DuplicateCheckResult(is_duplicate={self.is_duplicate}, type='{self.match_type}', id='{self.matching_expense_id}')>"


class DuplicateBillDetectorService:
    """
    Scans incoming bills and existing records for potential double billing or fraudulent duplicate submissions.
    """

    def __init__(self, database_session: Session):
        self.database_session = database_session

    @staticmethod
    def _quantize(val: Any) -> Decimal:
        if val is None:
            return Decimal("0.00")
        if not isinstance(val, Decimal):
            val = Decimal(str(val))
        return val.quantize(TWO_DECIMAL_PLACES, rounding=ROUND_HALF_UP)

    def check_for_duplicate(
        self,
        vendor_id: str,
        bill_reference: str,
        total_amount: Decimal,
        expense_date: date,
        days_window: int = 30,
        exclude_expense_id: Optional[str] = None,
    ) -> DuplicateCheckResult:
        """
        Check if a candidate bill is an exact or likely duplicate of any existing bill in the database.
        """
        quantized_target_amount = self._quantize(total_amount)

        # Rule 1: Exact Reference Match on same vendor
        exact_query = (
            self.database_session.query(Expense)
            .filter(
                Expense.vendor_id == vendor_id,
                Expense.bill_reference == bill_reference
            )
        )
        if exclude_expense_id:
            exact_query = exact_query.filter(Expense.expense_id != exclude_expense_id)

        exact_match = exact_query.first()
        if exact_match:
            return DuplicateCheckResult(
                is_duplicate=True,
                match_type="EXACT_REFERENCE",
                matching_expense_id=exact_match.expense_id,
                confidence_score=1.0,
                explanation=(
                    f"Exact duplicate detected: Vendor '{vendor_id}' already has bill "
                    f"'{exact_match.expense_id}' with reference '{bill_reference}'."
                )
            )

        # Rule 2: Likely Amount & Proximity Date Match on same vendor
        start_date_boundary = expense_date - timedelta(days=days_window)
        end_date_boundary = expense_date + timedelta(days=days_window)

        proximity_query = (
            self.database_session.query(Expense)
            .filter(
                Expense.vendor_id == vendor_id,
                Expense.expense_date.between(start_date_boundary, end_date_boundary)
            )
        )
        if exclude_expense_id:
            proximity_query = proximity_query.filter(Expense.expense_id != exclude_expense_id)

        candidates = proximity_query.all()
        for candidate in candidates:
            candidate_amount = self._quantize(candidate.total_amount)
            if candidate_amount == quantized_target_amount:
                days_gap = abs((expense_date - candidate.expense_date).days)
                return DuplicateCheckResult(
                    is_duplicate=True,
                    match_type="LIKELY_AMOUNT_DATE",
                    matching_expense_id=candidate.expense_id,
                    confidence_score=0.90 if days_gap <= 7 else 0.75,
                    explanation=(
                        f"Likely duplicate detected: Vendor '{vendor_id}' has existing bill "
                        f"'{candidate.expense_id}' with identical total amount Rs.{quantized_target_amount:,.2f} "
                        f"submitted {days_gap} day(s) apart ({candidate.expense_date} vs {expense_date})."
                    )
                )

        return DuplicateCheckResult(
            is_duplicate=False,
            match_type="NONE",
            matching_expense_id=None,
            confidence_score=0.0,
            explanation="No duplicate bill detected; bill appears legitimate."
        )

    def scan_database_for_all_suspect_duplicates(
        self,
        days_window: int = 30
    ) -> List[Dict[str, Any]]:
        """
        Audits all expenses in the database to identify pairs of suspicious duplicates.
        """
        all_expenses = self.database_session.query(Expense).order_by(Expense.expense_date).all()
        suspect_duplicate_pairs = []
        inspected_ids = set()

        for exp in all_expenses:
            inspected_ids.add(exp.expense_id)
            result = self.check_for_duplicate(
                vendor_id=exp.vendor_id,
                bill_reference=exp.bill_reference,
                total_amount=exp.total_amount,
                expense_date=exp.expense_date,
                days_window=days_window,
                exclude_expense_id=exp.expense_id,
            )
            if result.is_duplicate and result.matching_expense_id not in inspected_ids:
                suspect_duplicate_pairs.append({
                    "primary_bill_id": exp.expense_id,
                    "suspect_duplicate_id": result.matching_expense_id,
                    "vendor_id": exp.vendor_id,
                    "amount": self._quantize(exp.total_amount),
                    "match_type": result.match_type,
                    "explanation": result.explanation,
                })

        return suspect_duplicate_pairs
