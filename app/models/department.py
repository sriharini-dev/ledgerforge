from typing import List, Optional
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class Department(Base):
    __tablename__ = "departments"

    department_id: Mapped[str] = mapped_column(String(10), primary_key=True)
    department_name: Mapped[str] = mapped_column(String(100), nullable=False)
    cost_center: Mapped[str] = mapped_column(String(20), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)

    roles: Mapped[List["Role"]] = relationship("Role", back_populates="department")
    employees: Mapped[List["Employee"]] = relationship("Employee", back_populates="department")
    assignments: Mapped[List["EmployeeAssignment"]] = relationship(
        "EmployeeAssignment", back_populates="department"
    )

    def __repr__(self) -> str:
        return f"<Department(id='{self.department_id}', name='{self.department_name}')>"
