from decimal import Decimal
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.invoice import Invoice, Client

OPEN_INVOICE_STATUSES = ["SENT", "OVERDUE", "PARTIALLY_PAID"]


class AccountsReceivableReportService:
    def __init__(self, database_session: Session):
        self.database_session = database_session

    def calculate_total_open_accounts_receivable_balance(self) -> Decimal:
        aggregated_balance = (
            self.database_session.query(func.sum(Invoice.balance_due))
            .filter(Invoice.status.in_(OPEN_INVOICE_STATUSES))
            .scalar()
        )
        return Decimal(str(aggregated_balance or "0.00"))

    def generate_client_receivables_summary_list(
        self,
        target_client_identifier: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        query = (
            self.database_session.query(
                Invoice.client_id,
                Client.client_name,
                func.count(Invoice.invoice_id).label("open_invoice_count"),
                func.sum(Invoice.total_amount).label("total_billed_amount"),
                func.sum(Invoice.amount_paid).label("total_paid_amount"),
                func.sum(Invoice.balance_due).label("total_outstanding_balance"),
            )
            .join(Client, Invoice.client_id == Client.client_id)
            .filter(Invoice.status.in_(OPEN_INVOICE_STATUSES))
            .group_by(Invoice.client_id, Client.client_name)
            .order_by(func.sum(Invoice.balance_due).desc())
        )

        if target_client_identifier:
            query = query.filter(Invoice.client_id == target_client_identifier)

        results = []
        for row in query.all():
            results.append({
                "client_id": row.client_id,
                "client_name": row.client_name,
                "open_invoice_count": int(row.open_invoice_count),
                "total_billed_amount": Decimal(str(row.total_billed_amount or "0.00")),
                "total_paid_amount": Decimal(str(row.total_paid_amount or "0.00")),
                "total_outstanding_balance": Decimal(str(row.total_outstanding_balance or "0.00")),
            })

        return results
