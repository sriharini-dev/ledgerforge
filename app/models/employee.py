from datetime import date
from decimal import Decimal
from typing import List, Optional
from sqlalchemy import Date, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class Employee(Base):
    __tablename__ = "employees"

    employee_id: Mapped[str] = mapped_column(String(10), primary_key=True)
    first_name: Mapped[str] = mapped_column(String(50), nullable=False)
    last_name: Mapped[str] = mapped_column(String(50), nullable=False)
    full_name: Mapped[str] = mapped_column(String(100), nullable=False)
    work_email: Mapped[str] = mapped_column(String(100), nullable=False, unique=True, index=True)
    gender: Mapped[str] = mapped_column(String(20), nullable=False)
    date_of_birth: Mapped[date] = mapped_column(Date, nullable=False)
    hire_date: Mapped[date] = mapped_column(Date, nullable=False)
    exit_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    employment_status: Mapped[str] = mapped_column(String(30), nullable=False)
    employment_type: Mapped[str] = mapped_column(String(30), nullable=False)

    department_id: Mapped[str] = mapped_column(
        String(10), ForeignKey("departments.department_id"), nullable=False, index=True
    )
    role_id: Mapped[str] = mapped_column(
        String(10), ForeignKey("roles.role_id"), nullable=False, index=True
    )
    manager_id: Mapped[Optional[str]] = mapped_column(
        String(10), ForeignKey("employees.employee_id"), nullable=True, index=True
    )

    work_location: Mapped[str] = mapped_column(String(50), nullable=False)
    work_mode: Mapped[str] = mapped_column(String(20), nullable=False)
    highest_education: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    prior_experience_years: Mapped[Optional[Decimal]] = mapped_column(Numeric(4, 1), nullable=True)
    career_gap_months: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    commute_distance_km: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 2), nullable=True)
    pf_applicable: Mapped[str] = mapped_column(String(1), nullable=False, default="Y")
    esi_applicable: Mapped[str] = mapped_column(String(1), nullable=False, default="N")
    notice_period_days: Mapped[int] = mapped_column(Integer, nullable=False, default=30)
    resignation_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    exit_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    exit_reason: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    created_at: Mapped[Optional[date]] = mapped_column(Date, nullable=True)

    department: Mapped["Department"] = relationship("Department", back_populates="employees")
    role: Mapped["Role"] = relationship("Role", back_populates="employees")
    manager: Mapped[Optional["Employee"]] = relationship(
        "Employee", remote_side=[employee_id], back_populates="direct_reports"
    )
    direct_reports: Mapped[List["Employee"]] = relationship(
        "Employee", back_populates="manager"
    )
    assignments: Mapped[List["EmployeeAssignment"]] = relationship(
        "EmployeeAssignment",
        foreign_keys="EmployeeAssignment.employee_id",
        back_populates="employee",
    )

    def __repr__(self) -> str:
        return f"<Employee(id='{self.employee_id}', name='{self.full_name}')>"
