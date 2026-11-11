from datetime import datetime
from decimal import Decimal
from sqlalchemy import Boolean, Column, DateTime, Integer, Numeric, String
from app.database import Base


class StatutoryRate(Base):
    __tablename__ = "statutory_rates"

    id = Column(Integer, primary_key=True, autoincrement=True)
    financial_year = Column(String(10), nullable=False, default="2024-2025", index=True)
    pf_employee_rate = Column(Numeric(5, 2), nullable=False, default=Decimal("12.00"))
    pf_employer_rate = Column(Numeric(5, 2), nullable=False, default=Decimal("12.00"))
    pf_wage_ceiling = Column(Numeric(12, 2), nullable=False, default=Decimal("15000.00"))
    
    esi_employee_rate = Column(Numeric(5, 2), nullable=False, default=Decimal("0.75"))
    esi_employer_rate = Column(Numeric(5, 2), nullable=False, default=Decimal("3.25"))
    esi_wage_limit = Column(Numeric(12, 2), nullable=False, default=Decimal("21000.00"))
    
    pt_monthly = Column(Numeric(10, 2), nullable=False, default=Decimal("200.00"))
    pt_gross_threshold = Column(Numeric(12, 2), nullable=False, default=Decimal("25000.00"))
    
    ot_multiplier = Column(Numeric(4, 2), nullable=False, default=Decimal("2.00"))
    ot_monthly_cap_hours = Column(Numeric(5, 2), nullable=False, default=Decimal("50.00"))
    working_hours_per_month = Column(Numeric(6, 2), nullable=False, default=Decimal("208.00"))
    
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
