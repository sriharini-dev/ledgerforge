from datetime import datetime
from decimal import Decimal
from sqlalchemy import Boolean, Column, DateTime, Integer, Numeric, String
from app.database import Base


class TaxParameter(Base):
    __tablename__ = "tax_parameters"

    id = Column(Integer, primary_key=True, autoincrement=True)
    financial_year = Column(String(10), nullable=False, default="2024-2025", index=True)
    regime = Column(String(20), nullable=False, default="NEW", index=True)
    standard_deduction = Column(Numeric(12, 2), nullable=False, default=Decimal("75000.00"))
    rebate_threshold = Column(Numeric(12, 2), nullable=False, default=Decimal("1200000.00"))
    cess_rate = Column(Numeric(6, 4), nullable=False, default=Decimal("0.0400"))
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
