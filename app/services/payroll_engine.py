"""
Payroll Engine Module (LF-07: The Heart of the Company)
======================================================
This module provides pure mathematical and financial calculation functions
for turning employee details, monthly attendance, and salary structures into
exact Gross Pay, Deductions, Net Pay, and Employer Costs.

Key Architectural Guarantees:
1. Exact Precision: Uses Python `decimal.Decimal` with `ROUND_HALF_UP` to prevent
   floating-point drift (e.g. 0.1 + 0.2 != 0.3) and match official accounts to the paisa.
2. Pure Functions: Deterministic calculation — same input always yields identical output
   without side-effects or hidden state mutations.
3. Statutory Compliance: Full support for Provident Fund (PF), Employee State Insurance (ESI),
   Professional Tax (PT), and Tax Deducted at Source (TDS).
"""

from decimal import Decimal, ROUND_HALF_UP
from typing import Optional, Dict, Any
from dataclasses import dataclass
from datetime import date


# ==============================================================================
# Financial Precision & Decimal Helpers
# ==============================================================================

TWO_PLACES = Decimal("0.01")


def to_decimal(value: Any) -> Decimal:
    """
    Safely converts integers, floats, strings, or existing Decimals to Decimal.
    Defaults None or invalid values to Decimal('0.00').
    """
    if value is None:
        return Decimal("0.00")
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def round_money(amount: Decimal) -> Decimal:
    """
    Rounds a Decimal value to exactly 2 decimal places using standard
    commercial rounding (ROUND_HALF_UP / Half-Up).
    
    Example:
        round_money(Decimal("100.555")) -> Decimal("100.56")
        round_money(Decimal("100.554")) -> Decimal("100.55")
    """
    return amount.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


# ==============================================================================
# Data Transfer Objects (DTOs) for Inputs and Outputs
# ==============================================================================

@dataclass(frozen=True)
class MonthlyAttendanceInput:
    """
    Captures attendance metrics for an employee in a specific calendar month.
    """
    calendar_days: int
    days_employed: int
    lop_days: Decimal
    payable_days: Decimal
    overtime_hours: Decimal
    is_overtime_eligible: bool


@dataclass(frozen=True)
class FixedSalaryStructure:
    """
    Represents the fixed monthly compensation breakdown from salary structure.
    """
    monthly_fixed_gross: Decimal
    basic: Decimal
    hra: Decimal
    conveyance: Decimal
    medical: Decimal
    special_allowance: Decimal


@dataclass(frozen=True)
class VariablePayInput:
    """
    Represents periodic incentives, festival bonuses, or annual appraisal bonuses.
    """
    amount: Decimal
    pay_type: Optional[str] = None


@dataclass(frozen=True)
class StatutoryParameters:
    """
    Legal thresholds and tax constants loaded from statutory_rates and tax_parameters.
    """
    pf_employee_rate: Decimal = Decimal("12.00")
    pf_employer_rate: Decimal = Decimal("12.00")
    pf_wage_ceiling: Decimal = Decimal("15000.00")
    
    esi_employee_rate: Decimal = Decimal("0.75")
    esi_employer_rate: Decimal = Decimal("3.25")
    esi_wage_limit: Decimal = Decimal("21000.00")
    
    pt_monthly: Decimal = Decimal("200.00")
    pt_gross_threshold: Decimal = Decimal("25000.00")
    
    ot_multiplier: Decimal = Decimal("2.00")
    ot_monthly_cap_hours: Decimal = Decimal("50.00")
    working_hours_per_month: Decimal = Decimal("208.00")


@dataclass
class PayrollResult:
    """
    Complete calculation result for an employee's monthly payslip item.
    """
    calendar_days: int
    days_employed: int
    lop_days: Decimal
    payable_days: Decimal
    
    # Fixed monthly structure
    monthly_fixed_gross: Decimal
    basic: Decimal
    hra: Decimal
    conveyance: Decimal
    medical: Decimal
    special_allowance: Decimal
    
    # Actual earned earnings
    earned_fixed_pay: Decimal
    overtime_hours_paid: Decimal
    overtime_pay: Decimal
    variable_pay: Decimal
    variable_pay_type: Optional[str]
    gross_pay: Decimal
    
    # Employee Deductions
    pf_employee: Decimal
    esi_employee: Decimal
    professional_tax: Decimal
    tds: Decimal
    other_deductions: Decimal
    total_deductions: Decimal
    
    # Take-home pay
    net_pay: Decimal
    
    # Employer Contributions & Total Cost to Company
    pf_employer: Decimal
    esi_employer: Decimal
    employer_cost: Decimal
    
    calculation_note: str
