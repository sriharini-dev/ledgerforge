"""Verbose version of SalaryRevision model (Phase 1).

Captures every salary change event with detailed column metadata.
"""

from sqlalchemy import Column, String, Date, Text, Numeric, ForeignKey
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

class SalaryRevision(Base):
    """SQLAlchemy ORM model representing a salary‑change event for an employee.

    Each revision opens a new salary period (rows in ``salary_structures``) and
    closes the previous one. Using Decimal ``Numeric`` ensures exact monetary
    representation.
    """
    __tablename__ = "salary_revisions"

    # Primary key – unique identifier for the revision
    revision_id = Column(
        String,
        primary_key=True,
        index=True,
        nullable=False,
        comment="Unique ID for this salary revision (e.g., SR‑00001)",
    )
    # Employee whose salary is being changed
    employee_id = Column(
        String,
        ForeignKey("employees.employee_id"),
        nullable=False,
        comment="Employee affected by this revision",
    )
    # Date the new salary becomes effective (first day of the new period)
    effective_from = Column(
        Date,
        nullable=False,
        comment="Effective start date of the new salary (inclusive)",
    )
    # Human‑readable reason (Joining, Annual Increment, Promotion, etc.)
    revision_reason = Column(
        Text,
        nullable=False,
        comment="Why this revision occurred",
    )
    # Annual salary before the change (may be NULL for joining)
    previous_annual_fixed = Column(
        Numeric(12, 2),
        nullable=True,
        comment="Previous annual fixed salary (NULL for first joining)",
    )
    # Annual salary after the change – the new figure
    new_annual_fixed = Column(
        Numeric(12, 2),
        nullable=False,
        comment="New annual fixed salary after this revision",
    )
    # Percentage increase/decrease (optional)
    pct_change = Column(
        Numeric(5, 2),
        nullable=True,
        comment="Percentage change (e.g., 3.5 for a 3.5% raise)",
    )
    # Role the employee holds after the revision (optional)
    role_id_after = Column(
        String,
        ForeignKey("roles.role_id"),
        nullable=True,
        comment="Role ID after the revision, if it changed",
    )
    # Who approved the revision (user ID/email, optional)
    approved_by = Column(
        String,
        nullable=True,
        comment="User who approved the salary change",
    )
    # Timestamp of when the record was created
    created_at = Column(
        Date,
        nullable=False,
        comment="Date this revision record was created",
    )

    # Relationship to SalaryStructure rows opened by this revision
    structures = relationship("SalaryStructure", backref="revision")

    def __repr__(self) -> str:
        """Debug representation showing key fields."""
        return (
            f"<SalaryRevision id={self.revision_id!r} emp={self.employee_id!r} "
            f"effective={self.effective_from!s} reason={self.revision_reason!r}>"
        )
