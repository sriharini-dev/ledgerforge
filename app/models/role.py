from decimal import Decimal
from typing import List
from sqlalchemy import ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class Role(Base):
    __tablename__ = "roles"

    role_id: Mapped[str] = mapped_column(String(10), primary_key=True)
    department_id: Mapped[str] = mapped_column(
        String(10), ForeignKey("departments.department_id"), nullable=False, index=True
    )
    role_title: Mapped[str] = mapped_column(String(100), nullable=False)
    level: Mapped[int] = mapped_column(Integer, nullable=False)
    grade: Mapped[str] = mapped_column(String(50), nullable=False)
    band_min_annual: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    band_mid_annual: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    band_max_annual: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    overtime_eligible: Mapped[str] = mapped_column(String(1), nullable=False, default="N")
    band_year: Mapped[int] = mapped_column(Integer, nullable=False, default=2026)

    department: Mapped["Department"] = relationship("Department", back_populates="roles")
    employees: Mapped[List["Employee"]] = relationship("Employee", back_populates="role")
    assignments: Mapped[List["EmployeeAssignment"]] = relationship(
        "EmployeeAssignment", back_populates="role"
    )

    def __repr__(self) -> str:
        return f"<Role(id='{self.role_id}', title='{self.role_title}')>"
