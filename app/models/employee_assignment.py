from datetime import date
from typing import Optional
from sqlalchemy import Date, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class EmployeeAssignment(Base):
    __tablename__ = "employee_assignments"

    assignment_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    employee_id: Mapped[str] = mapped_column(
        String(10), ForeignKey("employees.employee_id"), nullable=False, index=True
    )
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    effective_to: Mapped[Optional[date]] = mapped_column(Date, nullable=True)

    department_id: Mapped[str] = mapped_column(
        String(10), ForeignKey("departments.department_id"), nullable=False, index=True
    )
    role_id: Mapped[str] = mapped_column(
        String(10), ForeignKey("roles.role_id"), nullable=False, index=True
    )
    job_level: Mapped[int] = mapped_column(Integer, nullable=False)
    manager_id: Mapped[Optional[str]] = mapped_column(
        String(10), ForeignKey("employees.employee_id"), nullable=True, index=True
    )
    change_reason: Mapped[str] = mapped_column(String(100), nullable=False)

    employee: Mapped["Employee"] = relationship(
        "Employee", foreign_keys=[employee_id], back_populates="assignments"
    )
    department: Mapped["Department"] = relationship("Department", back_populates="assignments")
    role: Mapped["Role"] = relationship("Role", back_populates="assignments")
    manager: Mapped[Optional["Employee"]] = relationship("Employee", foreign_keys=[manager_id])

    def __repr__(self) -> str:
        return f"<EmployeeAssignment(id='{self.assignment_id}', employee='{self.employee_id}')>"
