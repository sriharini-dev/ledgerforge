from decimal import Decimal
from datetime import date, datetime
from typing import Optional, List
from sqlalchemy import (
    Column,
    String,
    Integer,
    Numeric,
    Date,
    DateTime,
    ForeignKey,
    Index,
)
from sqlalchemy.orm import relationship

from app.database import Base


class Client(Base):
    __tablename__ = "clients"

    client_id = Column(String(50), primary_key=True, index=True)
    client_name = Column(String(200), nullable=False)
    industry = Column(String(100), nullable=True)
    city = Column(String(100), nullable=True)
    state_or_region = Column(String(100), nullable=True)
    country = Column(String(100), nullable=True, default="India")
    client_type = Column(String(50), nullable=True)
    gst_registration = Column(String(50), nullable=True)
    payment_terms_days = Column(Integer, nullable=False, default=30)
    payment_behaviour = Column(String(50), nullable=True)
    primary_service_line = Column(String(100), nullable=True)
    contact_email = Column(String(150), nullable=True)
    onboarded_on = Column(Date, nullable=True)
    is_active = Column(String(1), nullable=False, default="Y")

    invoices = relationship("Invoice", back_populates="client")


class Invoice(Base):
    __tablename__ = "invoices"

    invoice_id = Column(String(50), primary_key=True, index=True)
    invoice_number = Column(String(100), unique=True, nullable=False, index=True)
    client_id = Column(String(50), ForeignKey("clients.client_id"), nullable=False, index=True)
    invoice_date = Column(Date, nullable=False)
    due_date = Column(Date, nullable=False)
    service_line_account = Column(Integer, nullable=False, default=4001)
    currency = Column(String(10), nullable=False, default="INR")
    subtotal = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    gst_rate_percent = Column(Numeric(5, 2), nullable=False, default=Decimal("18.00"))
    gst_amount = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    total_amount = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    amount_paid = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    balance_due = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    status = Column(String(30), nullable=False, default="DRAFT", index=True)
    last_payment_date = Column(Date, nullable=True)
    po_number = Column(String(100), nullable=True)
    carried_in_from_prior_period = Column(String(1), nullable=False, default="N")
    created_by = Column(String(50), nullable=False, default="SYSTEM")
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    ledger_entry_id = Column(String(50), nullable=True)

    client = relationship("Client", back_populates="invoices")
    items = relationship("InvoiceItem", back_populates="invoice", cascade="all, delete-orphan")
    payments = relationship("InvoicePayment", back_populates="invoice", cascade="all, delete-orphan")


class InvoiceItem(Base):
    __tablename__ = "invoice_items"

    invoice_item_id = Column(String(50), primary_key=True, index=True)
    invoice_id = Column(String(50), ForeignKey("invoices.invoice_id"), nullable=False, index=True)
    line_no = Column(Integer, nullable=False)
    description = Column(String(255), nullable=False)
    quantity = Column(Numeric(10, 2), nullable=False, default=Decimal("1.00"))
    unit_price = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    amount = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    revenue_account = Column(Integer, nullable=False, default=4001)

    invoice = relationship("Invoice", back_populates="items")


class InvoicePayment(Base):
    __tablename__ = "invoice_payments"

    payment_id = Column(String(50), primary_key=True, index=True)
    invoice_id = Column(String(50), ForeignKey("invoices.invoice_id"), nullable=False, index=True)
    payment_date = Column(Date, nullable=False)
    amount = Column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    payment_mode = Column(String(50), nullable=False, default="BANK_TRANSFER")
    reference_no = Column(String(100), nullable=True)
    received_by = Column(String(50), nullable=False, default="SYSTEM")
    ledger_entry_id = Column(String(50), nullable=True)

    invoice = relationship("Invoice", back_populates="payments")
