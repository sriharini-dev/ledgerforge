from typing import List, Optional
from sqlalchemy import Column, Integer, String
from sqlalchemy.orm import relationship

from app.database import Base


class Vendor(Base):
    __tablename__ = "vendors"

    vendor_id = Column(String(50), primary_key=True, index=True)
    vendor_name = Column(String(200), nullable=False, index=True)
    primary_expense_account = Column(Integer, nullable=False, default=5101)
    payment_terms_days = Column(Integer, nullable=False, default=30)
    city = Column(String(100), nullable=True)
    gst_registration = Column(String(50), nullable=True)
    is_active = Column(String(1), nullable=False, default="Y")

    expenses = relationship("Expense", back_populates="vendor")

    def __repr__(self) -> str:
        return f"<Vendor(vendor_id='{self.vendor_id}', vendor_name='{self.vendor_name}')>"
