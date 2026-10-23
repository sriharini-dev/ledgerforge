# Readable SalaryStructure model (Phase 1)

from sqlalchemy import Column, String, Date, Numeric, ForeignKey
from sqlalchemy.orm import declarative_base, relationship

# Base is imported from the project's central module; we use a fresh Base for illustration
Base = declarative_base()

class SalaryStructure(Base):
    """Readable version of the SalaryStructure model.

    Represents one component of an employee's salary package for a given
    effective date range.
    """

    __tablename__ = "salary_structures"

    # Primary key for the row
    structure_id = Column(String, primary_key=True, index=True)
    # FK to the employee this row belongs to
    employee_id = Column(String, ForeignKey("employees.employee_id"), nullable=False)
    # Which component (BASIC, HRA, etc.) this row represents
    component_id = Column(String, ForeignKey("salary_components.component_id"), nullable=False)
    component_name = Column(String, nullable=False)
    component_type = Column(String, nullable=False)
    # Amount for this component (stored as Decimal for financial precision)
    monthly_amount = Column(Numeric(12, 2), nullable=False)
    # Effective period – start is required, end may be NULL (means "still active")
    effective_from = Column(Date, nullable=False)
    effective_to = Column(Date, nullable=True)
    # FK to the revision that created this row
    revision_id = Column(String, ForeignKey("salary_revisions.revision_id"), nullable=False)

    # Convenience relationship to the component definition
    component = relationship("SalaryComponent", backref="salary_structures")

    def __repr__(self) -> str:
        return (
            f"<SalaryStructure id={self.structure_id} emp={self.employee_id} "
            f"comp={self.component_id} {self.effective_from}..{self.effective_to}>"
        )
