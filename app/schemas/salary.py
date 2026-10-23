"""
Pydantic Schemas for Salary and Compensation Endpoints.
Task 5_05: Schemas for current salary structures, history, and revisions.
"""

from datetime import date
from decimal import Decimal
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field


class SalaryComponentItemResponse(BaseModel):
    """Schema representing an individual salary component breakdown line."""
    model_config = ConfigDict(from_attributes=True)

    structure_id: str = Field(description="Unique salary structure entry ID")
    component_id: str = Field(description="Code for component, e.g. BASIC, HRA")
    component_name: str = Field(description="Display title of the component")
    component_type: str = Field(description="Component type (EARNING, DEDUCTION, EMPLOYER_CONTRIBUTION)")
    monthly_amount: Decimal = Field(description="Monthly allocated amount in currency units")
    effective_from: date = Field(description="Date when this allocation begins")
    effective_to: Optional[date] = Field(None, description="Date when this allocation expires, or None if active")
    revision_id: str = Field(description="Associated salary revision record ID")


class EmployeeSalaryStructureResponse(BaseModel):
    """Schema representing an employee's salary structure summary as of a specific date."""
    employee_id: str = Field(description="Employee identifier")
    as_of_date: date = Field(description="Calendar query date evaluated for active compensation")
    monthly_earnings: Decimal = Field(description="Total monthly earnings before deductions")
    monthly_deductions: Decimal = Field(description="Total monthly statutory and optional deductions")
    monthly_employer_contributions: Decimal = Field(description="Total employer side contributions")
    monthly_net_take_home: Decimal = Field(description="Net monthly estimated take home")
    annual_gross_fixed: Decimal = Field(description="Calculated annual fixed compensation")
    components: List[SalaryComponentItemResponse] = Field(description="Individual component breakdown")


class SalaryRevisionHistoryItemResponse(BaseModel):
    """Schema representing a historical salary revision milestone."""
    model_config = ConfigDict(from_attributes=True)

    revision_id: str = Field(description="Revision record identifier")
    employee_id: str = Field(description="Employee ID")
    effective_from: date = Field(description="Effective commencement date")
    revision_reason: str = Field(description="Reason for adjustment")
    previous_annual_fixed: Optional[Decimal] = Field(None, description="Previous annual compensation total")
    new_annual_fixed: Decimal = Field(description="New revised annual compensation total")
    pct_change: Optional[Decimal] = Field(None, description="Percentage change")
    role_id_after: Optional[str] = Field(None, description="Role ID after change")
    approved_by: Optional[str] = Field(None, description="Approver identifier")
    created_at: date = Field(description="Entry creation date")


class SalaryRevisionCreateRequest(BaseModel):
    """Schema for requesting a new salary revision."""
    new_annual_fixed: Decimal = Field(gt=0, description="Revised annual fixed amount")
    effective_from: date = Field(description="Effective date of new structure")
    revision_reason: str = Field(description="Reason for revision (e.g. Promotion, Annual Increment)")
    role_id_after: Optional[str] = Field(None, description="New role code if promoted")
    approved_by: Optional[str] = Field(None, description="Approving manager or authority")
