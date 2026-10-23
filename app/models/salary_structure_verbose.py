'''Verbose version of SalaryStructure model (Phase 1)'''

from sqlalchemy import Column, String, Date, Numeric, ForeignKey
from sqlalchemy.orm import declarative_base, relationship
from .salary_components import SalaryComponent

Base = declarative_base()

class SalaryStructure(Base):
    """SQLAlchemy ORM model representing a salary component row for an employee.

    Each row ties an employee to a specific salary component (e.g., BASIC, HRA)
    for a defined period. The combination of ``effective_from`` and
    ``effective_to`` enables effective‑dated queries.
    """

    __tablename__ = "salary_structures"

    # Primary key – unique identifier for the row
    structure_id = Column(
        String,
        primary_key=True,
        index=True,
        nullable=False,
        comment="Unique ID for this salary‑structure row",
    )
    # Foreign key to the employee table
    employee_id = Column(
        String,
        ForeignKey("employees.employee_id"),
        nullable=False,
        comment="Employee this salary component belongs to",
    )
    # Which component (BASIC, HRA, etc.) this row represents
    component_id = Column(
        String,
        ForeignKey("salary_components.component_id"),
        nullable=False,
        comment="Reference to salary_components table",
    )
    component_name = Column(
        String,
        nullable=False,
        comment="Denormalized name of the component for convenience",
    )
    component_type = Column(
        String,
        nullable=False,
        comment="EARNING, DEDUCTION, or EMPLOYER_CONTRIBUTION",
    )
    # Monetary amount stored with Decimal precision (12 digits total, 2 after decimal)
    monthly_amount = Column(
        Numeric(12, 2),
        nullable=False,
        comment="Amount for this component for the month",
    )
    effective_from = Column(
        Date,
        nullable=False,
        comment="Start date of validity (inclusive)",
    )
    effective_to = Column(
        Date,
        nullable=True,
        comment="End date of validity (inclusive). NULL = still active",
    )
    # Link back to the revision that created this row
    revision_id = Column(
        String,
        ForeignKey("salary_revisions.revision_id"),
        nullable=False,
        comment="Revision that opened this salary period",
    )

    # Relationship to component definition for easy access
    component = relationship("SalaryComponent", backref="salary_structures")

    def __repr__(self) -> str:
        """Debug representation showing key identifiers and date range."""
        return (
            f"<SalaryStructure id={self.structure_id!r} emp={self.employee_id!r} "
            f"comp={self.component_id!r} {self.effective_from!s}..{self.effective_to!s}>"
        )
