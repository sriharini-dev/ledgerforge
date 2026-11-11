"""
SalaryComponent SQLAlchemy ORM Model.
Phase 2: Database models for salary structure and revisions.

Defines component types, taxability, and fixed/variable calculation indicators.
"""

from typing import List, Optional
from sqlalchemy import Boolean, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class SalaryComponent(Base):
    """
    SQLAlchemy ORM model representing salary component definitions.

    Attributes:
        component_id: Short unique identifier code (e.g. 'BASIC', 'HRA').
        component_name: Full descriptive name of the component.
        component_type: Component category ('EARNING', 'DEDUCTION', 'EMPLOYER_CONTRIBUTION').
        taxable: Boolean flag indicating if the component is subject to taxation.
        calculation_rule: Optional textual description or formula for calculation.
        is_fixed: Boolean flag indicating if the amount is fixed or formula-derived.
    """

    __tablename__ = "salary_components"

    component_id: Mapped[str] = mapped_column(
        String(20),
        primary_key=True,
        index=True,
        nullable=False,
        comment="Unique component code, e.g. BASIC, HRA, CONV",
    )
    component_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        comment="Full descriptive name of the component",
    )
    component_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        comment="Component category (EARNING, DEDUCTION, EMPLOYER_CONTRIBUTION)",
    )
    taxable: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        comment="Indicates whether this component is taxable income",
    )
    calculation_rule: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Human-readable formula or computation logic",
    )
    is_fixed: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        comment="Indicates if component is fixed amount or dynamic percentage",
    )

    structures: Mapped[List["SalaryStructure"]] = relationship(
        "SalaryStructure",
        back_populates="salary_component",
    )

    def __repr__(self) -> str:
        return (
            f"<SalaryComponent(component_id={self.component_id!r}, "
            f"component_name={self.component_name!r}, "
            f"component_type={self.component_type!r}, "
            f"taxable={self.taxable!r}, "
            f"is_fixed={self.is_fixed!r})>"
        )
