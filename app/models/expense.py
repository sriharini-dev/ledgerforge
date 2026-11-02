"""
Expense Model: Represents operational expenses and vendor bills.
Enforces the bill lifecycle (SUBMITTED -> APPROVED -> PAID), tracking submitter,
approver (Separation of Duties), and double-entry ledger postings.
"""

from decimal import Decimal
from datetime import date, datetime
from typing import Optional
from sqlalchemy import (
    Column,
    String,
    Integer,
    Numeric,
    Date,
    DateTime,
    ForeignKey,
    Index,
    CheckConstraint,
)
from sqlalchemy.orm import relationship

from app.database import Base


class Expense(Base):
    """
    Blueprint representing vendor bills and operational expenditure records.
    Controls the flow from submission to manager approval to financial disbursement.
    """
    __tablename__ = "expenses"

    expense_id = Column(String(50), primary_key=True, index=True)
    expense_date = Column(Date, nullable=False, index=True)
    category_account = Column(Integer, nullable=False, default=5101, index=True)
    vendor_id = Column(String(50), ForeignKey("vendors.vendor_id"), nullable=False, index=True)
    bill_reference = Column(String(100), nullable=False, index=True)
    description = Column(String(255), nullable=True)
    department_id = Column(String(10), ForeignKey("departments.department_id"), nullable=True, index=True)
    
    # Financial breakdown using high precision Decimal
    amount_excl_gst = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    gst_rate_percent = Column(Numeric(5, 2), nullable=False, default=Decimal("0.00"))
    gst_amount = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    total_amount = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    
    # Timelines and lifecycle status
    due_date = Column(Date, nullable=False)
    paid_date = Column(Date, nullable=True)
    status = Column(String(30), nullable=False, default="SUBMITTED", index=True)
    payment_mode = Column(String(50), nullable=True)
    
    # Internal controls & Separation of Duties tracking
    submitted_by = Column(String(10), ForeignKey("employees.employee_id"), nullable=True, index=True)
    approved_by = Column(String(10), ForeignKey("employees.employee_id"), nullable=True, index=True)
    
    # Dual-phase ledger posting tracking identifiers
    ledger_entry_id = Column(String(50), nullable=True, index=True)
    payment_ledger_entry_id = Column(String(50), nullable=True, index=True)
    
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    # Relationships
    vendor = relationship("Vendor", back_populates="expenses")
    department = relationship("Department")
    submitter = relationship("Employee", foreign_keys=[submitted_by])
    approver = relationship("Employee", foreign_keys=[approved_by])

    def __repr__(self) -> str:
        return (
            f"<Expense(expense_id='{self.expense_id}', "
            f"vendor_id='{self.vendor_id}', "
            f"amount={self.total_amount}, "
            f"status='{self.status}')>"
        )
