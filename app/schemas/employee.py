"""
Employee Pydantic validation and serialization schemas.
Provides explicit data validation for incoming employee payloads
and secure serialization models that protect sensitive fields (e.g. date of birth) in list responses.
"""
from datetime import date
from decimal import Decimal
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field


# ==============================================================================
# INPUT SCHEMAS (Requests from Client / Frontend to API)
# ==============================================================================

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


class EmployeeUpdate(BaseModel):
    """
    Schema for validating incoming HTTP PATCH payloads when partially updating an employee.
    All fields are completely optional so callers only transmit fields that have actually changed.
    """
    first_name: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=50,
        description="Updated legal first name",
    )
    last_name: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=50,
        description="Updated legal last name",
    )
    work_email: Optional[EmailStr] = Field(
        default=None,
        description="Updated corporate email address",
    )
    gender: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=20,
        description="Updated gender identity",
    )
    date_of_birth: Optional[date] = Field(
        default=None,
        description="Updated date of birth",
    )
    hire_date: Optional[date] = Field(
        default=None,
        description="Updated hiring date",
    )
    employment_status: Optional[str] = Field(
        default=None,
        max_length=30,
        description="Updated employment status (e.g., Active, On Leave, Resigned)",
    )
    employment_type: Optional[str] = Field(
        default=None,
        max_length=30,
        description="Updated contract type (e.g., Permanent, Contractor)",
    )
    department_id: Optional[str] = Field(
        default=None,
        max_length=10,
        description="Updated department identifier",
    )
    role_id: Optional[str] = Field(
        default=None,
        max_length=10,
        description="Updated role identifier",
    )
    manager_id: Optional[str] = Field(
        default=None,
        max_length=10,
        description="Updated reporting manager employee ID",
    )
    work_location: Optional[str] = Field(
        default=None,
        max_length=50,
        description="Updated primary work location",
    )
    work_mode: Optional[str] = Field(
        default=None,
        max_length=20,
        description="Updated work arrangement mode",
    )
    highest_education: Optional[str] = Field(
        default=None,
        max_length=50,
        description="Updated highest education qualification",
    )
    prior_experience_years: Optional[Decimal] = Field(
        default=None,
        description="Updated prior experience duration",
    )
    career_gap_months: Optional[int] = Field(
        default=None,
        description="Updated career gap duration",
    )
    commute_distance_km: Optional[Decimal] = Field(
        default=None,
        description="Updated commute distance in km",
    )
    pf_applicable: Optional[str] = Field(
        default=None,
        max_length=1,
        description="Updated PF applicability flag ('Y' or 'N')",
    )
    esi_applicable: Optional[str] = Field(
        default=None,
        max_length=1,
        description="Updated ESI applicability flag ('Y' or 'N')",
    )
    notice_period_days: Optional[int] = Field(
        default=None,
        description="Updated notice period days",
    )

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "work_email": "rohan.newemail@znova-demo.example",
                "work_location": "Chennai",
                "work_mode": "Remote",
                "department_id": "D02",
                "role_id": "R005",
            }
        },
    )


# ==============================================================================
# OUTPUT / RESPONSE SCHEMAS (Data Sent from API to Client / Frontend)
# ==============================================================================

class EmployeeListItemResponse(BaseModel):
    """
    Public summary schema returned by GET /employees list and search endpoints.
    IMPORTANT PRIVACY REQUIREMENT:
    Sensitive fields (specifically 'date_of_birth') are strictly omitted
    to protect employee personal data privacy across general workforce listings.
    """
    employee_id: str = Field(..., description="Unique company employee identifier (e.g. EMP-0001)")
    first_name: str = Field(..., description="Legal first name of the employee")
    last_name: str = Field(..., description="Legal last name of the employee")
    full_name: str = Field(..., description="Concatenated full legal name of the employee")
    work_email: str = Field(..., description="Corporate email address")
    gender: str = Field(..., description="Gender identity")
    hire_date: date = Field(..., description="Date on which employee joined the company")
    exit_date: Optional[date] = Field(default=None, description="Date on which employee separated, if applicable")
    employment_status: str = Field(..., description="Current status (e.g. Active, Resigned, Terminated)")
    employment_type: str = Field(..., description="Type of contract (e.g. Permanent, Contractor)")
    department_id: str = Field(..., description="Department code identifier")
    role_id: str = Field(..., description="Job role code identifier")
    manager_id: Optional[str] = Field(default=None, description="Direct reporting manager employee ID")
    work_location: str = Field(..., description="Primary office work location")
    work_mode: str = Field(..., description="Work mode arrangement (e.g. Onsite, Hybrid, Remote)")

    model_config = ConfigDict(from_attributes=True)


class EmployeeDetailResponse(BaseModel):
    """
    Complete detailed schema returned when querying a single employee via GET /employees/{id}.
    Includes full profile attributes including date_of_birth, statutory flags, and compensation readiness.
    """
    employee_id: str = Field(..., description="Unique company employee identifier")
    first_name: str = Field(..., description="Legal first name of the employee")
    last_name: str = Field(..., description="Legal last name of the employee")
    full_name: str = Field(..., description="Concatenated full legal name of the employee")
    work_email: str = Field(..., description="Corporate email address")
    gender: str = Field(..., description="Gender identity")
    date_of_birth: date = Field(..., description="Date of birth (sensitive personal detail)")
    hire_date: date = Field(..., description="Company joining date")
    exit_date: Optional[date] = Field(default=None, description="Company exit separation date")
    employment_status: str = Field(..., description="Current employment status")
    employment_type: str = Field(..., description="Employment contract category")
    department_id: str = Field(..., description="Department code identifier")
    role_id: str = Field(..., description="Job role code identifier")
    manager_id: Optional[str] = Field(default=None, description="Direct reporting manager ID")
    work_location: str = Field(..., description="Office work location")
    work_mode: str = Field(..., description="Work mode arrangement")
    highest_education: Optional[str] = Field(default=None, description="Highest educational credential")
    prior_experience_years: Optional[Decimal] = Field(default=None, description="Prior industry experience duration")
    career_gap_months: Optional[int] = Field(default=None, description="Career gap duration in months")
    commute_distance_km: Optional[Decimal] = Field(default=None, description="Commute distance in kilometers")
    pf_applicable: str = Field(..., description="Provident fund statutory applicability ('Y' or 'N')")
    esi_applicable: str = Field(..., description="ESI statutory applicability ('Y' or 'N')")
    notice_period_days: int = Field(..., description="Notice period duration in days")
    resignation_date: Optional[date] = Field(default=None, description="Date formal resignation was tendered")
    exit_type: Optional[str] = Field(default=None, description="Separation category")
    exit_reason: Optional[str] = Field(default=None, description="Documented reason for company separation")
    created_at: Optional[date] = Field(default=None, description="Record creation timestamp")

    model_config = ConfigDict(from_attributes=True)


class PaginatedEmployeeResponse(BaseModel):
    """
    Standard envelope schema for paginated workforce lists returned by GET /employees.
    Wraps employee items along with explicit pagination metadata.
    """
    items: List[EmployeeListItemResponse] = Field(
        ...,
        description="List of employee summaries for the requested page (excludes sensitive date_of_birth)",
    )
    total_count: int = Field(
        ...,
        description="Total number of employees matching the filter criteria across all pages",
    )
    page: int = Field(
        ...,
        ge=1,
        description="Current 1-indexed page number",
    )
    page_size: int = Field(
        ...,
        ge=1,
        le=100,
        description="Number of employee items displayed per page",
    )
    total_pages: int = Field(
        ...,
        ge=0,
        description="Total calculated page count based on total_count and page_size",
    )

    model_config = ConfigDict(from_attributes=True)
