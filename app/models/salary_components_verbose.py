"""Verbose version of SalaryComponent model (Phase 1) with explicit column arguments and docstrings.

This version shows every SQLAlchemy argument in a fully‑expanded form, making the
code easy to follow for newcomers while still being functionally identical to the
readable version above.
"""

from sqlalchemy import Column, String, Boolean, Text
from sqlalchemy.orm import declarative_base

# Base class used across the project – imported from a central location in the
# real code base.  Here we declare a fresh one for illustration.
Base = declarative_base()

class SalaryComponent(Base):
    """SQLAlchemy ORM model representing a single salary component.

    Attributes
    ----------
    component_id : str
        Primary key – short identifier like ``BASIC`` or ``HRA``.
    component_name : str
        Human‑readable name of the component.
    component_type : str
        Category – ``EARNING``, ``DEDUCTION`` or ``EMPLOYER_CONTRIBUTION``.
    taxable : bool
        Whether the component is taxable (True = Y, False = N).
    calculation_rule : str | None
        Textual description of how the amount is calculated. May be ``None``
        for fixed‑amount components.
    is_fixed : bool
        Flag indicating if the component amount is a fixed figure (True) or
        derived from a formula (False).
    """

    __tablename__ = "salary_components"

    component_id = Column(
        String,
        primary_key=True,
        index=True,
        nullable=False,
        comment="Short code, e.g., 'BASIC'",
    )
    component_name = Column(
        String,
        nullable=False,
        comment="Full descriptive name of the component",
    )
    component_type = Column(
        String,
        nullable=False,
        comment="EARNING, DEDUCTION, or EMPLOYER_CONTRIBUTION",
    )
    taxable = Column(
        Boolean,
        nullable=False,
        comment="True if component is taxable, otherwise False",
    )
    calculation_rule = Column(
        Text,
        nullable=True,
        comment="Formula or rule used to compute the component amount",
    )
    is_fixed = Column(
        Boolean,
        nullable=False,
        comment="True if amount is a fixed value, False if calculated",
    )

    def __repr__(self) -> str:
        """Represent the object for debugging purposes.

        Returns
        -------
        str
            A concise string containing the ID and name.
        """
        return f"<SalaryComponent id={self.component_id!r} name={self.component_name!r}>"
