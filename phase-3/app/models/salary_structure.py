
from datetime import date
from decimal import Decimal
from typing import Optional
from sqlalchemy import Date, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class SalaryStructure(Base):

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
