from datetime import datetime
from decimal import Decimal
from sqlalchemy import Boolean, Column, DateTime, Integer, Numeric, String
from app.database import Base


class TaxSlab(Base):
    __tablename__ = "tax_slabs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    financial_year = Column(String(10), nullable=False, default="2024-2025", index=True)
    regime = Column(String(20), nullable=False, default="NEW", index=True)
    slab_order = Column(Integer, nullable=False, default=1)
    from_amount = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    to_amount = Column(Numeric(14, 2), nullable=True)  # None represents upper infinity
    rate = Column(Numeric(6, 4), nullable=False, default=Decimal("0.0000"))
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
