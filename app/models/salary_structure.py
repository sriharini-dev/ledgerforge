"""
SalaryStructure SQLAlchemy ORM Model.
Phase 2: Database models for salary structure and revisions.

Defines effective-dated component breakdowns of an employee's monthly pay.
"""

from datetime import date
from decimal import Decimal
from typing import Optional
from sqlalchemy import Date, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class SalaryStructure(Base):
    """
    SQLAlchemy ORM model representing component allocations in an employee's pay package.

    Attributes:
        structure_id: Unique structure entry identifier (e.g. 'SS-000001').
        employee_id: Identifier of the associated employee.
        component_id: Code referencing salary_components.component_id.
        component_name: Denormalized component name for fast access.
        component_type: Component category ('EARNING', 'DEDUCTION', 'EMPLOYER_CONTRIBUTION').
        monthly_amount: Monthly value allocated for this component.
        effective_from: Beginning date when this component allocation is valid (inclusive).
        effective_to: Termination date of this component allocation (inclusive), or None if active.
        revision_id: Identifier referencing the triggering salary_revisions record.
    """

    __tablename__ = "salary_structures"

    structure_id: Mapped[str] = mapped_column(
        String(20),
        primary_key=True,
        index=True,
        nullable=False,
        comment="Unique identifier for salary structure record, e.g. SS-000001",
    )
    employee_id: Mapped[str] = mapped_column(
        String(20),
        ForeignKey("employees.employee_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
        comment="Foreign key referencing employees.employee_id",
    )
    component_id: Mapped[str] = mapped_column(
        String(20),
        ForeignKey("salary_components.component_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
        comment="Foreign key referencing salary_components.component_id",
    )
    component_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        comment="Name of component at the time of assignment",
    )
    component_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        comment="Component category (EARNING, DEDUCTION, EMPLOYER_CONTRIBUTION)",
    )
    monthly_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        comment="Monthly allocated amount for this component",
    )
    effective_from: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        index=True,
        comment="Start date of salary component validity (inclusive)",
    )
    effective_to: Mapped[Optional[date]] = mapped_column(
        Date,
        nullable=True,
        index=True,
        comment="End date of salary component validity (inclusive), NULL if currently active",
    )
    revision_id: Mapped[str] = mapped_column(
        String(20),
        ForeignKey("salary_revisions.revision_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Foreign key referencing triggering salary revision",
    )

    employee: Mapped["Employee"] = relationship(
        "Employee",
        backref="salary_structures",
    )
    salary_component: Mapped["SalaryComponent"] = relationship(
        "SalaryComponent",
        back_populates="structures",
    )
    salary_revision: Mapped["SalaryRevision"] = relationship(
        "SalaryRevision",
        back_populates="structures",
    )

    def __repr__(self) -> str:
        return (
            f"<SalaryStructure(structure_id={self.structure_id!r}, "
            f"employee_id={self.employee_id!r}, "
            f"component_id={self.component_id!r}, "
            f"monthly_amount={self.monthly_amount!r}, "
            f"effective_from={self.effective_from!r}, "
            f"effective_to={self.effective_to!r})>"
        )
