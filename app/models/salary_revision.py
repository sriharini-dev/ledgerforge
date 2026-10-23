"""
SalaryRevision SQLAlchemy ORM Model.
Phase 2: Database models for salary structure and revisions.

Tracks employee compensation adjustments (promotions, increments, joins).
"""

from datetime import date
from decimal import Decimal
from typing import List, Optional
from sqlalchemy import Date, ForeignKey, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class SalaryRevision(Base):
    """
    SQLAlchemy ORM model representing salary revision events for employees.

    Attributes:
        revision_id: Unique revision identifier (e.g. 'SR-00001').
        employee_id: Identifier of the employee receiving the revision.
        effective_from: Date when the new salary terms take effect.
        revision_reason: Reason for change (e.g. 'Joining', 'Annual Increment', 'Promotion').
        previous_annual_fixed: Previous annual compensation total before this change.
        new_annual_fixed: Updated annual fixed compensation total.
        pct_change: Percentage increment or change.
        role_id_after: Role identifier associated with this compensation revision.
        approved_by: User or manager identifier who authorized this revision.
        created_at: Audit date when this revision entry was created.
    """

    __tablename__ = "salary_revisions"

    revision_id: Mapped[str] = mapped_column(
        String(20),
        primary_key=True,
        index=True,
        nullable=False,
        comment="Unique identifier for salary revision, e.g. SR-00001",
    )
    employee_id: Mapped[str] = mapped_column(
        String(20),
        ForeignKey("employees.employee_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
        comment="Foreign key referencing employees.employee_id",
    )
    effective_from: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        index=True,
        comment="Effective date when revised salary structure begins",
    )
    revision_reason: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Reason describing why the salary changed",
    )
    previous_annual_fixed: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment="Previous annual fixed compensation in currency units",
    )
    new_annual_fixed: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        comment="New annual fixed compensation in currency units",
    )
    pct_change: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(5, 2),
        nullable=True,
        comment="Percentage change in annual fixed salary",
    )
    role_id_after: Mapped[Optional[str]] = mapped_column(
        String(20),
        ForeignKey("roles.role_id", ondelete="SET NULL"),
        nullable=True,
        comment="Role assigned to employee after revision",
    )
    approved_by: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        comment="Identifier of manager or admin who authorized revision",
    )
    created_at: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        comment="Date record was generated",
    )

    employee: Mapped["Employee"] = relationship(
        "Employee",
        backref="salary_revisions",
    )
    role: Mapped[Optional["Role"]] = relationship(
        "Role",
        backref="salary_revisions",
    )
    structures: Mapped[List["SalaryStructure"]] = relationship(
        "SalaryStructure",
        back_populates="salary_revision",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return (
            f"<SalaryRevision(revision_id={self.revision_id!r}, "
            f"employee_id={self.employee_id!r}, "
            f"effective_from={self.effective_from!r}, "
            f"new_annual_fixed={self.new_annual_fixed!r})>"
        )
