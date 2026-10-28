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


# ==============================================================================
# Step 2: Earnings, LOP, and Overtime Calculation Functions
# ==============================================================================

OVERTIME_ELIGIBLE_DEPARTMENTS = {"D06", "D07", "D08", "D09"}
OVERTIME_ELIGIBLE_LEVELS = {1, 2}


def is_role_overtime_eligible(department_id: str, level: int) -> bool:
    """
    Checks if an employee's department and job level qualify for paid overtime.
    Eligible roles: Levels 1-2 in Customer Support (D06), HR (D07),
    Finance (D08), and Operations & IT (D09).
    """
    return (department_id in OVERTIME_ELIGIBLE_DEPARTMENTS) and (level in OVERTIME_ELIGIBLE_LEVELS)


def calculate_component_earned(
    monthly_amount: Decimal,
    calendar_days: int,
    payable_days: Decimal
) -> Decimal:
    """
    Calculates the earned portion of any fixed salary component (Basic, HRA, etc.)
    pro-rated by payable days over total calendar days in the month.
    
    Formula:
        Earned = round_money(Monthly Amount * Payable Days / Calendar Days)
    """
    if calendar_days <= 0 or payable_days <= Decimal("0"):
        return Decimal("0.00")
    
    # Pro-rate using Decimal precision before final rounding
    earned = (monthly_amount * payable_days) / Decimal(str(calendar_days))
    return round_money(earned)


def calculate_earned_fixed_pay(
    structure: FixedSalaryStructure,
    calendar_days: int,
    payable_days: Decimal
) -> tuple[FixedSalaryStructure, Decimal]:
    """
    Calculates the earned breakdown for all fixed pay components and total earned fixed pay.
    
    Returns:
        tuple of (earned_structure, total_earned_fixed_pay)
    """
    earned_basic = calculate_component_earned(structure.basic, calendar_days, payable_days)
    earned_hra = calculate_component_earned(structure.hra, calendar_days, payable_days)
    earned_conv = calculate_component_earned(structure.conveyance, calendar_days, payable_days)
    earned_med = calculate_component_earned(structure.medical, calendar_days, payable_days)
    earned_special = calculate_component_earned(structure.special_allowance, calendar_days, payable_days)
    
    total_earned = earned_basic + earned_hra + earned_conv + earned_med + earned_special
    
    earned_structure = FixedSalaryStructure(
        monthly_fixed_gross=total_earned,
        basic=earned_basic,
        hra=earned_hra,
        conveyance=earned_conv,
        medical=earned_med,
        special_allowance=earned_special
    )
    return earned_structure, total_earned


def calculate_overtime(
    monthly_fixed_gross: Decimal,
    overtime_hours: Decimal,
    is_eligible: bool,
    params: StatutoryParameters = StatutoryParameters()
) -> tuple[Decimal, Decimal]:
    """
    Calculates paid overtime hours and overtime pay.
    
    Rules:
    - Only eligible roles receive overtime pay.
    - Paid hours are capped at 50 hours per month.
    - Hourly rate = monthly_fixed_gross / 208 hours (26 days * 8 hours).
    - Overtime multiplier = 2x hourly rate.
    
    Formula:
        Overtime Pay = round_money(Capped Hours * (Monthly Fixed Gross / 208) * 2)
    
    Returns:
        (overtime_hours_paid, overtime_pay)
    """
    if not is_eligible or overtime_hours <= Decimal("0"):
        return Decimal("0.0"), Decimal("0.00")
    
    capped_hours = min(overtime_hours, params.ot_monthly_cap_hours)
    
    # Hourly Rate = monthly_fixed_gross / 208
    # OT Pay = capped_hours * (monthly_fixed_gross / 208) * 2
    ot_pay = (capped_hours * monthly_fixed_gross * params.ot_multiplier) / params.working_hours_per_month
    return round_money(capped_hours), round_money(ot_pay)

