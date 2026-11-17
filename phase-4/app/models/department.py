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

    associated_roles: Mapped[List["Role"]] = relationship(
        "Role",
        back_populates="owning_department",
        cascade="all, delete-orphan",
    )
    assigned_employees: Mapped[List["Employee"]] = relationship(
        "Employee",
        back_populates="assigned_department",
    )
    assignment_history_records: Mapped[List["EmployeeAssignment"]] = relationship(
        "EmployeeAssignment",
        back_populates="assigned_department",
    )

    @property
    def display_title(self) -> str:
        return f"{self.department_name} ({self.cost_center})"

    @property
    def has_description(self) -> bool:
        return bool(self.description and self.description.strip())

    def __repr__(self) -> str:
        return (
            f"Department(id={self.department_id!r}, "
            f"name={self.department_name!r}, "
            f"cost_center={self.cost_center!r})"
        )

    def __str__(self) -> str:
        return self.display_title
