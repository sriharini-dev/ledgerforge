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


class PayrollRun(Base):
    __tablename__ = "payroll_runs"

    run_id = Column(String(50), primary_key=True, index=True)
    period_start = Column(Date, nullable=False, index=True)
    period_end = Column(Date, nullable=False, index=True)
    pay_date = Column(Date, nullable=True)

    employees_paid = Column(Integer, nullable=False, default=0)
    total_gross = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    total_deductions = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    total_net = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    total_employer_contributions = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    total_employer_cost = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))

    status = Column(String(30), nullable=False, default="DRAFT", index=True)
    run_by = Column(String(50), nullable=True)
    approved_by = Column(String(50), nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    approved_at = Column(DateTime, nullable=True)

    idempotency_key = Column(String(100), unique=True, nullable=True, index=True)
    journal_entry_id = Column(String(50), nullable=True, index=True)
    calculation_version = Column(String(50), nullable=False, default="payroll-engine-1.0")

    items = relationship("PayrollItem", back_populates="payroll_run", cascade="all, delete-orphan")


class PayrollItem(Base):
    __tablename__ = "payroll_items"

    payroll_item_id = Column(String(50), primary_key=True, index=True)
    run_id = Column(String(50), ForeignKey("payroll_runs.run_id"), nullable=False, index=True)
    employee_id = Column(String(10), ForeignKey("employees.employee_id"), nullable=False, index=True)

    period_start = Column(Date, nullable=False)
    period_end = Column(Date, nullable=False)
    department_id = Column(String(10), nullable=True)
    role_id = Column(String(10), nullable=True)

    calendar_days = Column(Integer, nullable=False, default=30)
    days_employed = Column(Integer, nullable=False, default=30)
    lop_days = Column(Numeric(5, 2), nullable=False, default=Decimal("0.00"))
    payable_days = Column(Numeric(5, 2), nullable=False, default=Decimal("30.00"))

    monthly_fixed_gross = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    basic = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    hra = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    conveyance = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    medical = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    special_allowance = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))

    earned_fixed_pay = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    overtime_hours_paid = Column(Numeric(6, 2), nullable=False, default=Decimal("0.00"))
    overtime_pay = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    variable_pay = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    variable_pay_type = Column(String(100), nullable=True)
    gross_pay = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))

    pf_employee = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    esi_employee = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    professional_tax = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    tds = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    other_deductions = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    total_deductions = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))

    net_pay = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    pf_employer = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    esi_employer = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    employer_cost = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))

    calculation_note = Column(String(255), nullable=True)

    payroll_run = relationship("PayrollRun", back_populates="items")
    employee = relationship("Employee")
