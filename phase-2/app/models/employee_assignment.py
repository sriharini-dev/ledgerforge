from datetime import date
from typing import Optional
from sqlalchemy import Date, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class EmployeeAssignment(Base):
    __tablename__ = "employee_assignments"

    assignment_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    employee_id: Mapped[str] = mapped_column(
        String(10),
        ForeignKey("employees.employee_id"),
        nullable=False,
        index=True,
    )
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    effective_to: Mapped[Optional[date]] = mapped_column(Date, nullable=True)

    department_id: Mapped[str] = mapped_column(
        String(10),
        ForeignKey("departments.department_id"),
        nullable=False,
        index=True,
    )
    role_id: Mapped[str] = mapped_column(
        String(10),
        ForeignKey("roles.role_id"),
        nullable=False,
        index=True,
    )
    job_level: Mapped[int] = mapped_column(Integer, nullable=False)
    manager_id: Mapped[Optional[str]] = mapped_column(
        String(10),
        ForeignKey("employees.employee_id"),
        nullable=True,
        index=True,
    )
    change_reason: Mapped[str] = mapped_column(String(100), nullable=False)

    assigned_employee: Mapped["Employee"] = relationship(
        "Employee",
        foreign_keys=[employee_id],
        back_populates="career_assignment_history",
    )
    assigned_department: Mapped["Department"] = relationship(
        "Department",
        back_populates="assignment_history_records",
    )
    assigned_role: Mapped["Role"] = relationship(
        "Role",
        back_populates="assignment_history_records",
    )
    assigned_reporting_manager: Mapped[Optional["Employee"]] = relationship(
        "Employee",
        foreign_keys=[manager_id],
    )

    @property
    def is_currently_active_assignment(self) -> bool:
        return self.effective_to is None

    @property
    def is_assignment_closed(self) -> bool:
        return self.effective_to is not None

    def __repr__(self) -> str:
        return (
            f"EmployeeAssignment(id={self.assignment_id!r}, "
            f"employee_id={self.employee_id!r}, "
            f"effective_from={self.effective_from}, "
            f"effective_to={self.effective_to})"
        )

    def __str__(self) -> str:
        effective_range_description = (
            f"{self.effective_from} to Present"
            if self.is_currently_active_assignment
            else f"{self.effective_from} to {self.effective_to}"
        )
        return f"Assignment {self.assignment_id} ({self.employee_id}: {effective_range_description})"
