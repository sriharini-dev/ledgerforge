
from datetime import date
from decimal import Decimal
from typing import Optional
from sqlalchemy import Boolean, Date, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class LeaveType(Base):

    __tablename__ = "leave_types"

    leave_type_code: Mapped[str] = mapped_column(
        String(10),
        primary_key=True,
        index=True,
        nullable=False,
        comment="Short code identifying the leave type, e.g. CL, SL, EL",
    )
    leave_type_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        comment="Descriptive name of the leave type",
    )
    pay_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="PAID",
        comment="Pay classification, e.g. PAID, UNPAID",
    )
    annual_quota_days: Mapped[Decimal] = mapped_column(
        Numeric(5, 1),
        nullable=False,
        default=Decimal("0.0"),
        comment="Standard annual quota in days",
    )
    prorated_for_joiners: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        default="True",
        comment="Proration flag for employees joining mid-year ('True'/'False')",
    )
    carry_forward_allowed: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        default="False",
        comment="Flag indicating carry forward eligibility to the next financial year",
    )
    max_carry_forward_days: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="Maximum number of days eligible to roll over",
    )
    policy_note: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Explanatory guidelines, submission rules, or approval notes",
    )

    @property
    def is_paid(self) -> bool:
        return self.pay_type.upper() == "PAID"

    @property
    def can_carry_forward(self) -> bool:
        return str(self.carry_forward_allowed).strip().lower() in ("true", "1", "yes", "y")

    def __repr__(self) -> str:
        return (
            f"LeaveType(code={self.leave_type_code!r}, "
            f"name={self.leave_type_name!r}, "
            f"quota={self.annual_quota_days!r})"
        )

    def __str__(self) -> str:
        return f"{self.leave_type_name} ({self.leave_type_code})"


class LeaveBalance(Base):

    __tablename__ = "leave_balances"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
        comment="Surrogate integer primary key",
    )
    employee_id: Mapped[str] = mapped_column(
        String(10),
        ForeignKey("employees.employee_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
        comment="Reference to employees.employee_id",
    )
    as_of_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        comment="Effective snapshot date for these balances",
    )
    financial_year: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        index=True,
        comment="Target financial year identifier, e.g. FY2026-27",
    )
    cl_entitlement: Mapped[Decimal] = mapped_column(
        Numeric(5, 1),
        nullable=False,
        default=Decimal("0.0"),
        comment="Casual leave annual allocation",
    )
    cl_used: Mapped[Decimal] = mapped_column(
        Numeric(5, 1),
        nullable=False,
        default=Decimal("0.0"),
        comment="Casual leave consumed",
    )
    cl_balance: Mapped[Decimal] = mapped_column(
        Numeric(5, 1),
        nullable=False,
        default=Decimal("0.0"),
        comment="Casual leave remaining balance",
    )
    sl_entitlement: Mapped[Decimal] = mapped_column(
        Numeric(5, 1),
        nullable=False,
        default=Decimal("0.0"),
        comment="Sick leave annual allocation",
    )
    sl_used: Mapped[Decimal] = mapped_column(
        Numeric(5, 1),
        nullable=False,
        default=Decimal("0.0"),
        comment="Sick leave consumed",
    )
    sl_balance: Mapped[Decimal] = mapped_column(
        Numeric(5, 1),
        nullable=False,
        default=Decimal("0.0"),
        comment="Sick leave remaining balance",
    )
    el_used_fy: Mapped[Decimal] = mapped_column(
        Numeric(5, 1),
        nullable=False,
        default=Decimal("0.0"),
        comment="Earned leave used in this financial year",
    )
    el_balance: Mapped[Decimal] = mapped_column(
        Numeric(5, 1),
        nullable=False,
        default=Decimal("0.0"),
        comment="Earned leave available balance",
    )
    pending_days: Mapped[Decimal] = mapped_column(
        Numeric(5, 1),
        nullable=False,
        default=Decimal("0.0"),
        comment="Days locked across all pending leave applications",
    )

    employee: Mapped["Employee"] = relationship("Employee")

    @property
    def total_available_paid_leave(self) -> Decimal:
        return self.cl_balance + self.sl_balance + self.el_balance

    def __repr__(self) -> str:
        return (
            f"LeaveBalance(employee_id={self.employee_id!r}, "
            f"fy={self.financial_year!r}, "
            f"cl={self.cl_balance!r}, "
            f"sl={self.sl_balance!r}, "
            f"el={self.el_balance!r})"
        )

    def __str__(self) -> str:
        return f"Leave Balance for {self.employee_id} ({self.financial_year}): CL={self.cl_balance}, SL={self.sl_balance}, EL={self.el_balance}"


class LeaveRequest(Base):

    __tablename__ = "leave_requests"

    leave_request_id: Mapped[str] = mapped_column(
        String(20),
        primary_key=True,
        index=True,
        nullable=False,
        comment="Unique identifier for leave request, e.g. LR-000137",
    )
    employee_id: Mapped[str] = mapped_column(
        String(10),
        ForeignKey("employees.employee_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
        comment="Employee applying for leave",
    )
    leave_type_code: Mapped[str] = mapped_column(
        String(10),
        ForeignKey("leave_types.leave_type_code", ondelete="RESTRICT"),
        nullable=False,
        index=True,
        comment="Requested leave category code",
    )
    start_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        index=True,
        comment="Start date of leave (inclusive)",
    )
    end_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        index=True,
        comment="End date of leave (inclusive)",
    )
    days: Mapped[Decimal] = mapped_column(
        Numeric(5, 1),
        nullable=False,
        comment="Total billable leave days requested (excluding weekends & holidays)",
    )
    is_half_day: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="True if leave is for half working day",
    )
    half_day_session: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
        comment="Session indicator: FIRST_HALF or SECOND_HALF",
    )
    reason: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        comment="Employee-provided reason or justification",
    )
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="PENDING",
        index=True,
        comment="Request status: PENDING, APPROVED, REJECTED, CANCELLED",
    )
    applied_on: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        comment="Submission date of the request",
    )
    approver_id: Mapped[Optional[str]] = mapped_column(
        String(10),
        ForeignKey("employees.employee_id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
        comment="Employee ID of manager or HR approving the request",
    )
    decided_on: Mapped[Optional[date]] = mapped_column(
        Date,
        nullable=True,
        comment="Date of approval or rejection",
    )

    employee: Mapped["Employee"] = relationship("Employee", foreign_keys=[employee_id])
    approver: Mapped[Optional["Employee"]] = relationship("Employee", foreign_keys=[approver_id])
    leave_type: Mapped["LeaveType"] = relationship("LeaveType")

    @property
    def is_pending(self) -> bool:
        return self.status.upper() == "PENDING"

    @property
    def is_approved(self) -> bool:
        return self.status.upper() == "APPROVED"

    @property
    def is_rejected(self) -> bool:
        return self.status.upper() == "REJECTED"

    def __repr__(self) -> str:
        return (
            f"LeaveRequest(id={self.leave_request_id!r}, "
            f"employee={self.employee_id!r}, "
            f"type={self.leave_type_code!r}, "
            f"days={self.days!r}, "
            f"status={self.status!r})"
        )

    def __str__(self) -> str:
        return f"LeaveRequest {self.leave_request_id} ({self.employee_id}: {self.leave_type_code} for {self.days} days, {self.status})"
