"""
Attendance SQLAlchemy ORM Model.
Phase 2: Database models for attendance and leave tracking.

Tracks daily time logs, biometric check-in / check-out timestamps, overtime hours,
late arrivals, and data quality exceptions (e.g. MISSING_CHECKOUT).
"""

from datetime import date
from decimal import Decimal
from typing import Optional
from sqlalchemy import Date, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Attendance(Base):
    """
    SQLAlchemy ORM model representing daily attendance logs for each employee.

    Attributes:
        attendance_id: Unique record identifier (e.g. 'ATT-0000001').
        employee_id: Identifier of the employee whose attendance is logged.
        attendance_date: Calendar date of attendance.
        weekday: Name of the day of the week (e.g. 'Monday', 'Tuesday').
        status: Daily status code ('PRESENT', 'WFH', 'HALF_DAY_UNPAID', 'PAID_LEAVE', 'ABSENT_LOP').
        leave_type_code: Foreign key referencing leave_types if the day is marked as leave.
        check_in: Time string of check-in, e.g. '08:51' (or None if absent/on leave).
        check_out: Time string of check-out, e.g. '17:51' (or None if missing or absent).
        hours_worked: Total effective duration worked in decimal hours (e.g. 8.50).
        overtime_hours: Overtime duration accumulated beyond standard shift hours.
        late_flag: Flag indicating if the employee checked in after the grace period ('Y'/'N').
        source: System where log originated ('Biometric', 'Web Check-in', 'HR System').
        data_quality_flag: Exception flags, prominently 'MISSING_CHECKOUT' when check_out is null.
        department_id: Foreign key linking the employee's active department at that time.
    """

    __tablename__ = "attendance"

    attendance_id: Mapped[str] = mapped_column(
        String(20),
        primary_key=True,
        index=True,
        nullable=False,
        comment="Unique identifier for attendance log, e.g. ATT-0000001",
    )
    employee_id: Mapped[str] = mapped_column(
        String(10),
        ForeignKey("employees.employee_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
        comment="Foreign key referencing employees.employee_id",
    )
    attendance_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        index=True,
        comment="Calendar date of attendance",
    )
    weekday: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        comment="Day of the week name, e.g. Monday",
    )
    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        index=True,
        comment="Attendance status: PRESENT, WFH, HALF_DAY_UNPAID, PAID_LEAVE, ABSENT_LOP",
    )
    leave_type_code: Mapped[Optional[str]] = mapped_column(
        String(10),
        ForeignKey("leave_types.leave_type_code", ondelete="RESTRICT"),
        nullable=True,
        index=True,
        comment="Referenced leave type if status is PAID_LEAVE",
    )
    check_in: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
        comment="Check-in time (HH:MM)",
    )
    check_out: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
        comment="Check-out time (HH:MM)",
    )
    hours_worked: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(5, 2),
        nullable=True,
        comment="Total calculated hours worked during the day",
    )
    overtime_hours: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(5, 2),
        nullable=True,
        default=Decimal("0.0"),
        comment="Overtime hours worked beyond standard shift",
    )
    late_flag: Mapped[Optional[str]] = mapped_column(
        String(5),
        nullable=True,
        default="N",
        comment="Late arrival indicator ('Y'/'N')",
    )
    source: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        comment="Source of punch data: Biometric, Web Check-in, HR System",
    )
    data_quality_flag: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        index=True,
        comment="Data issue flag, e.g. MISSING_CHECKOUT",
    )
    department_id: Mapped[Optional[str]] = mapped_column(
        String(10),
        ForeignKey("departments.department_id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
        comment="Department of the employee on the date of attendance",
    )

    employee: Mapped["Employee"] = relationship("Employee")
    department: Mapped[Optional["Department"]] = relationship("Department")
    leave_type: Mapped[Optional["LeaveType"]] = relationship("LeaveType")

    @property
    def is_present(self) -> bool:
        """Return True if the employee physically or remotely attended work."""
        return self.status in ("PRESENT", "WFH")

    @property
    def is_wfh(self) -> bool:
        """Return True if worked from home."""
        return self.status == "WFH"

    @property
    def is_late(self) -> bool:
        """Return True if the employee was flagged as late."""
        return str(self.late_flag).strip().upper() == "Y"

    @property
    def has_missing_checkout(self) -> bool:
        """Return True if flagged with MISSING_CHECKOUT."""
        return str(self.data_quality_flag).strip().upper() == "MISSING_CHECKOUT"

    def __repr__(self) -> str:
        return (
            f"Attendance(id={self.attendance_id!r}, "
            f"employee={self.employee_id!r}, "
            f"date={self.attendance_date!r}, "
            f"status={self.status!r})"
        )

    def __str__(self) -> str:
        return f"{self.employee_id} on {self.attendance_date}: {self.status} (In: {self.check_in}, Out: {self.check_out})"
