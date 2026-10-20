from decimal import Decimal
from typing import List
from sqlalchemy import ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class Role(Base):
    __tablename__ = "roles"

    role_id: Mapped[str] = mapped_column(String(10), primary_key=True)
    department_id: Mapped[str] = mapped_column(
        String(10),
        ForeignKey("departments.department_id"),
        nullable=False,
        index=True,
    )
    role_title: Mapped[str] = mapped_column(String(100), nullable=False)
    level: Mapped[int] = mapped_column(Integer, nullable=False)
    grade: Mapped[str] = mapped_column(String(50), nullable=False)
    band_min_annual: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    band_mid_annual: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    band_max_annual: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    overtime_eligible: Mapped[str] = mapped_column(String(1), nullable=False, default="N")
    band_year: Mapped[int] = mapped_column(Integer, nullable=False, default=2026)

    owning_department: Mapped["Department"] = relationship(
        "Department",
        back_populates="associated_roles",
    )
    assigned_employees: Mapped[List["Employee"]] = relationship(
        "Employee",
        back_populates="assigned_role",
    )
    assignment_history_records: Mapped[List["EmployeeAssignment"]] = relationship(
        "EmployeeAssignment",
        back_populates="assigned_role",
    )

    @property
    def is_eligible_for_overtime(self) -> bool:
        return self.overtime_eligible.upper() == "Y"

    @property
    def annual_salary_spread_amount(self) -> Decimal:
        return self.band_max_annual - self.band_min_annual

    @property
    def formatted_salary_band_range(self) -> str:
        return f"{self.band_min_annual:,.2f} - {self.band_max_annual:,.2f} ({self.band_year})"

    def __repr__(self) -> str:
        return (
            f"Role(id={self.role_id!r}, "
            f"title={self.role_title!r}, "
            f"level={self.level}, "
            f"grade={self.grade!r})"
        )

    def __str__(self) -> str:
        return f"{self.role_title} ({self.grade})"
