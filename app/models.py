"""
LedgerForge — SQLAlchemy Database Models
LF-02: Organization & Employee Data Model

Tables:
  1. Department         -> departments table
  2. Role               -> roles table
  3. Employee           -> employees table (with self-referencing manager_id)
  4. EmployeeAssignment -> employee_assignments table (historical assignments)
"""

from datetime import date
from decimal import Decimal
from typing import Optional, List
from sqlalchemy import String, Integer, Numeric, Date, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .database import Base


class Department(Base):
    """
    Department Model (departments table)
    Primary Key: department_id (e.g. 'D00', 'D01')
    """
    __tablename__ = "departments"

    department_id: Mapped[str] = mapped_column(String(10), primary_key=True)
    department_name: Mapped[str] = mapped_column(String(100), nullable=False)
    cost_center: Mapped[str] = mapped_column(String(20), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)

    # Relationships
    roles: Mapped[List["Role"]] = relationship("Role", back_populates="department")
    employees: Mapped[List["Employee"]] = relationship("Employee", back_populates="department")
    assignments: Mapped[List["EmployeeAssignment"]] = relationship("EmployeeAssignment", back_populates="department")

    def __repr__(self) -> str:
        return f"<Department(id='{self.department_id}', name='{self.department_name}')>"


class Role(Base):
    """
    Role Model (roles table)
    Primary Key: role_id (e.g. 'R001')
    Foreign Key: department_id -> departments.department_id
    Note: Monetary salary bands use Numeric(12, 2) / Decimal for financial precision.
    """
    __tablename__ = "roles"

    role_id: Mapped[str] = mapped_column(String(10), primary_key=True)
    department_id: Mapped[str] = mapped_column(
        String(10),
        ForeignKey("departments.department_id"),
        nullable=False,
        index=True
    )
    role_title: Mapped[str] = mapped_column(String(100), nullable=False)
    level: Mapped[int] = mapped_column(Integer, nullable=False)
    grade: Mapped[str] = mapped_column(String(50), nullable=False)
    band_min_annual: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    band_mid_annual: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    band_max_annual: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    overtime_eligible: Mapped[str] = mapped_column(String(1), nullable=False, default="N")
    band_year: Mapped[int] = mapped_column(Integer, nullable=False, default=2026)

    # Relationships
    department: Mapped["Department"] = relationship("Department", back_populates="roles")
    employees: Mapped[List["Employee"]] = relationship("Employee", back_populates="role")
    assignments: Mapped[List["EmployeeAssignment"]] = relationship("EmployeeAssignment", back_populates="role")

    def __repr__(self) -> str:
        return f"<Role(id='{self.role_id}', title='{self.role_title}')>"


class Employee(Base):
    """
    Employee Model (employees table)
    Primary Key: employee_id (e.g. 'EMP-0001')
    Foreign Keys:
      - department_id -> departments.department_id
      - role_id       -> roles.role_id
      - manager_id    -> employees.employee_id (Self-referencing Foreign Key! CEO has None)
    """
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
    employment_status: Mapped[str] = mapped_column(String(30), nullable=False)  # Active, Resigned, etc.
    employment_type: Mapped[str] = mapped_column(String(30), nullable=False)    # Permanent, Fixed-Term Contract

    department_id: Mapped[str] = mapped_column(
        String(10),
        ForeignKey("departments.department_id"),
        nullable=False,
        index=True
    )
    role_id: Mapped[str] = mapped_column(
        String(10),
        ForeignKey("roles.role_id"),
        nullable=False,
        index=True
    )
    # Self-referencing FK: A manager is also an employee! CEO has manager_id = NULL
    manager_id: Mapped[Optional[str]] = mapped_column(
        String(10),
        ForeignKey("employees.employee_id"),
        nullable=True,
        index=True
    )

    work_location: Mapped[str] = mapped_column(String(50), nullable=False)
    work_mode: Mapped[str] = mapped_column(String(20), nullable=False)  # Onsite, Hybrid, Remote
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

    # Relationships
    department: Mapped["Department"] = relationship("Department", back_populates="employees")
    role: Mapped["Role"] = relationship("Role", back_populates="employees")
    manager: Mapped[Optional["Employee"]] = relationship(
        "Employee",
        remote_side=[employee_id],
        back_populates="direct_reports"
    )
    direct_reports: Mapped[List["Employee"]] = relationship(
        "Employee",
        back_populates="manager"
    )
    assignments: Mapped[List["EmployeeAssignment"]] = relationship(
        "EmployeeAssignment",
        foreign_keys="EmployeeAssignment.employee_id",
        back_populates="employee"
    )

    def __repr__(self) -> str:
        return f"<Employee(id='{self.employee_id}', name='{self.full_name}')>"


class EmployeeAssignment(Base):
    """
    EmployeeAssignment Model (employee_assignments table)
    Tracks historical and current job/department/manager transitions over time.
    Primary Key: assignment_id (e.g. 'AS-00001')
    """
    __tablename__ = "employee_assignments"

    assignment_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    employee_id: Mapped[str] = mapped_column(
        String(10),
        ForeignKey("employees.employee_id"),
        nullable=False,
        index=True
    )
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    # effective_to is nullable (NULL means this is the currently active assignment)
    effective_to: Mapped[Optional[date]] = mapped_column(Date, nullable=True)

    department_id: Mapped[str] = mapped_column(
        String(10),
        ForeignKey("departments.department_id"),
        nullable=False,
        index=True
    )
    role_id: Mapped[str] = mapped_column(
        String(10),
        ForeignKey("roles.role_id"),
        nullable=False,
        index=True
    )
    job_level: Mapped[int] = mapped_column(Integer, nullable=False)
    manager_id: Mapped[Optional[str]] = mapped_column(
        String(10),
        ForeignKey("employees.employee_id"),
        nullable=True,
        index=True
    )
    change_reason: Mapped[str] = mapped_column(String(100), nullable=False)

    # Relationships
    employee: Mapped["Employee"] = relationship(
        "Employee",
        foreign_keys=[employee_id],
        back_populates="assignments"
    )
    department: Mapped["Department"] = relationship("Department", back_populates="assignments")
    role: Mapped["Role"] = relationship("Role", back_populates="assignments")
    manager: Mapped[Optional["Employee"]] = relationship("Employee", foreign_keys=[manager_id])

    def __repr__(self) -> str:
        return f"<EmployeeAssignment(id='{self.assignment_id}', employee='{self.employee_id}', dept='{self.department_id}')>"
