"""
Employee Pydantic validation schemas.
Provides explicit data validation for incoming employee creation payloads.
"""
from datetime import date
from decimal import Decimal
from typing import Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class EmployeeCreate(BaseModel):
    """
    Schema for validating incoming HTTP POST payloads when creating a new employee.
    Enforces email format validation, required fields, and default constraints.
    """
    first_name: str = Field(
        ...,
        min_length=1,
        max_length=50,
        description="Legal first name of the employee",
    )
    last_name: str = Field(
        ...,
        min_length=1,
        max_length=50,
        description="Legal last name of the employee",
    )
    work_email: EmailStr = Field(
        ...,
        description="Unique corporate email address of the employee",
    )
    gender: str = Field(
        ...,
        min_length=1,
        max_length=20,
        description="Gender identity of the employee",
    )
    date_of_birth: date = Field(
        ...,
        description="Date of birth of the employee",
    )
    hire_date: date = Field(
        default_factory=date.today,
        description="Official company joining date of the employee",
    )
    employment_status: str = Field(
        default="Active",
        max_length=30,
        description="Current employment status (e.g., Active, Resigned, Terminated)",
    )
    employment_type: str = Field(
        default="Permanent",
        max_length=30,
        description="Type of employment contract (e.g., Permanent, Contractor, Intern)",
    )
    department_id: str = Field(
        ...,
        max_length=10,
        description="Foreign key identifier of the assigned department",
    )
    role_id: str = Field(
        ...,
        max_length=10,
        description="Foreign key identifier of the assigned role",
    )
    manager_id: Optional[str] = Field(
        default=None,
        max_length=10,
        description="Optional employee identifier of the direct reporting manager",
    )
    work_location: str = Field(
        default="Bangalore",
        max_length=50,
        description="Primary office location of the employee",
    )
    work_mode: str = Field(
        default="Hybrid",
        max_length=20,
        description="Work mode arrangement (e.g., Onsite, Hybrid, Remote)",
    )
    highest_education: Optional[str] = Field(
        default=None,
        max_length=50,
        description="Highest educational qualification attained by the employee",
    )
    prior_experience_years: Optional[Decimal] = Field(
        default=Decimal("0.0"),
        description="Prior total industry experience duration in years",
    )
    career_gap_months: Optional[int] = Field(
        default=0,
        description="Career gap duration measured in months",
    )
    commute_distance_km: Optional[Decimal] = Field(
        default=None,
        description="One-way commute travel distance in kilometers",
    )
    pf_applicable: str = Field(
        default="Y",
        max_length=1,
        description="Provident Fund statutory applicability flag ('Y' or 'N')",
    )
    esi_applicable: str = Field(
        default="N",
        max_length=1,
        description="Employee State Insurance statutory applicability flag ('Y' or 'N')",
    )
    notice_period_days: int = Field(
        default=30,
        description="Contractual notice period requirement in calendar days",
    )

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "first_name": "Rohan",
                "last_name": "Sharma",
                "work_email": "rohan.sharma@znova-demo.example",
                "gender": "Male",
                "date_of_birth": "1995-06-15",
                "hire_date": "2024-01-10",
                "department_id": "D01",
                "role_id": "R002",
                "manager_id": "EMP-0001",
                "work_location": "Bangalore",
                "work_mode": "Hybrid",
                "employment_status": "Active",
                "employment_type": "Permanent",
            }
        },
    )
