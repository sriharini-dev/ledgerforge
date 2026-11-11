from datetime import date, datetime
from decimal import Decimal
from typing import Optional
from sqlalchemy import (
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
)
from sqlalchemy.orm import relationship

from app.database import Base


class Expense(Base):
    __tablename__ = "expenses"

    expense_id = Column(String(50), primary_key=True, index=True)
    expense_date = Column(Date, nullable=False, index=True)
    category_account = Column(Integer, nullable=False, default=5101, index=True)
    vendor_id = Column(String(50), ForeignKey("vendors.vendor_id"), nullable=False, index=True)
    bill_reference = Column(String(100), nullable=False, index=True)
    description = Column(String(255), nullable=True)
    department_id = Column(String(10), ForeignKey("departments.department_id"), nullable=True, index=True)

    amount_excl_gst = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    gst_rate_percent = Column(Numeric(5, 2), nullable=False, default=Decimal("0.00"))
    gst_amount = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    total_amount = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))

    due_date = Column(Date, nullable=False)
    paid_date = Column(Date, nullable=True)
    status = Column(String(30), nullable=False, default="SUBMITTED", index=True)
    payment_mode = Column(String(50), nullable=True)

    submitted_by = Column(String(10), ForeignKey("employees.employee_id"), nullable=True, index=True)
    approved_by = Column(String(10), ForeignKey("employees.employee_id"), nullable=True, index=True)

    ledger_entry_id = Column(String(50), nullable=True, index=True)
    payment_ledger_entry_id = Column(String(50), nullable=True, index=True)

    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    vendor = relationship("Vendor", back_populates="expenses")
    department = relationship("Department")
    submitter = relationship("Employee", foreign_keys=[submitted_by])
    approver = relationship("Employee", foreign_keys=[approved_by])

    @property
    def is_submitted(self) -> bool:
        return self.status == "SUBMITTED"

    @property
    def is_approved(self) -> bool:
        return self.status == "APPROVED"

    @property
    def is_paid(self) -> bool:
        return self.status == "PAID"

    def __repr__(self) -> str:
        return (
            f"<Expense(expense_id='{self.expense_id}', "
            f"vendor_id='{self.vendor_id}', "
            f"amount={self.total_amount}, "
            f"status='{self.status}')>"
        )
