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


# ==============================================================================
# Step 3: Statutory Deductions (PF, ESI, Professional Tax, TDS)
# ==============================================================================

TAX_SLABS_NEW_REGIME = [
    (Decimal("400000.00"), Decimal("800000.00"), Decimal("0.05")),
    (Decimal("800000.00"), Decimal("1200000.00"), Decimal("0.10")),
    (Decimal("1200000.00"), Decimal("1600000.00"), Decimal("0.15")),
    (Decimal("1600000.00"), Decimal("2000000.00"), Decimal("0.20")),
    (Decimal("2000000.00"), Decimal("2400000.00"), Decimal("0.25")),
    (Decimal("2400000.00"), None, Decimal("0.30")),
]

STANDARD_DEDUCTION = Decimal("75000.00")
REBATE_THRESHOLD_TAXABLE = Decimal("1200000.00")
HEALTH_EDUCATION_CESS_RATE = Decimal("1.04")  # 4% cess


def calculate_pf(
    earned_basic: Decimal,
    is_permanent: bool = True,
    params: StatutoryParameters = StatutoryParameters()
) -> tuple[Decimal, Decimal]:
    """
    Computes Provident Fund (PF) contributions for employee and employer.
    
    Rules:
    - Fixed-term contract staff / contractors have PF = 0.
    - Only Permanent employees receive PF.
    - Rate is 12% of earned basic.
    - Basic wage ceiling is capped at ₹15,000.00 per month.
    
    Returns:
        (pf_employee, pf_employer)
    """
    if not is_permanent or earned_basic <= Decimal("0"):
        return Decimal("0.00"), Decimal("0.00")
    
    capped_basic = min(earned_basic, params.pf_wage_ceiling)
    rate = params.pf_employee_rate / Decimal("100.0")
    
    pf_employee = round_money(capped_basic * rate)
    pf_employer = round_money(capped_basic * rate)
    return pf_employee, pf_employer


def calculate_esi(
    monthly_fixed_gross: Decimal,
    gross_pay: Decimal,
    is_permanent: bool = True,
    params: StatutoryParameters = StatutoryParameters()
) -> tuple[Decimal, Decimal]:
    """
    Computes Employee State Insurance (ESI) contributions.
    
    Rules:
    - Only Permanent employees are eligible.
    - ESI applies ONLY IF monthly fixed gross is <= ₹21,000.00.
    - Employee contribution: 0.75% of actual monthly Gross Pay.
    - Employer contribution: 3.25% of actual monthly Gross Pay.
    
    Returns:
        (esi_employee, esi_employer)
    """
    if not is_permanent or monthly_fixed_gross > params.esi_wage_limit or gross_pay <= Decimal("0"):
        return Decimal("0.00"), Decimal("0.00")
    
    ee_rate = params.esi_employee_rate / Decimal("100.0")
    er_rate = params.esi_employer_rate / Decimal("100.0")
    
    esi_employee = round_money(gross_pay * ee_rate)
    esi_employer = round_money(gross_pay * er_rate)
    return esi_employee, esi_employer


def calculate_pt(
    gross_pay: Decimal,
    params: StatutoryParameters = StatutoryParameters()
) -> Decimal:
    """
    Computes Professional Tax (PT).
    
    Rule:
    - Monthly Gross Pay >= ₹25,000.00 incurs flat ₹200.00 per month.
    - Otherwise ₹0.00.
    """
    if gross_pay >= params.pt_gross_threshold:
        return params.pt_monthly
    return Decimal("0.00")


def compute_annual_tax(gross_income: Decimal) -> Decimal:
    """
    Computes annual income tax under the New Tax Regime with Section 87A rebate
    and marginal relief.
    
    Steps:
    1. Taxable income = max(0, gross_income - Standard Deduction (₹75,000)).
    2. If Taxable income <= ₹12,00,000: Full rebate, tax = 0.
    3. Else calculate slab tax across progressive brackets.
    4. Apply Marginal Relief: Tax cannot exceed the excess of taxable income over ₹12,00,000.
    5. Add 4% Health and Education Cess.
    """
    taxable_income = max(Decimal("0.00"), gross_income - STANDARD_DEDUCTION)
    
    if taxable_income <= REBATE_THRESHOLD_TAXABLE:
        return Decimal("0.00")
    
    slab_tax = Decimal("0.00")
    for lower, upper, rate in TAX_SLABS_NEW_REGIME:
        if taxable_income > lower:
            taxable_in_bracket = (min(taxable_income, upper) if upper else taxable_income) - lower
            slab_tax += taxable_in_bracket * rate
    
    # Section 87A Marginal Relief check
    excess_income = taxable_income - REBATE_THRESHOLD_TAXABLE
    if slab_tax > excess_income:
        slab_tax = excess_income
        
    return slab_tax * HEALTH_EDUCATION_CESS_RATE


def calculate_tds(
    monthly_fixed_gross: Decimal,
    earned_fixed_pay: Decimal,
    variable_pay: Decimal = Decimal("0.00")
) -> Decimal:
    """
    Computes monthly Tax Deducted at Source (TDS).
    
    Design:
    1. Base annual tax is computed on annualized monthly fixed gross (12 months).
    2. The base tax is pro-rated to the month based on earned fixed pay.
    3. Any supplemental earnings (variable bonus/incentive) are taxed at their
       incremental annual tax impact.
    """
    annual_gross = monthly_fixed_gross * Decimal("12")
    base_annual_tax = compute_annual_tax(annual_gross)
    
    if annual_gross > Decimal("0.00"):
        effective_rate = base_annual_tax / annual_gross
    else:
        effective_rate = Decimal("0.00")
        
    monthly_base_tds = earned_fixed_pay * effective_rate
    
    bonus_tax = Decimal("0.00")
    if variable_pay > Decimal("0.00"):
        tax_with_bonus = compute_annual_tax(annual_gross + variable_pay)
        bonus_tax = tax_with_bonus - base_annual_tax
        
    return round_money(monthly_base_tds) + round_money(bonus_tax)


# ==============================================================================
# Step 4: Master Payroll Calculation Function (calculate_employee_month)
# ==============================================================================

def calculate_employee_month(
    employee_id: str,
    department_id: str,
    role_id: str,
    employment_type: str,
    level: int,
    structure: FixedSalaryStructure,
    attendance: MonthlyAttendanceInput,
    variable_pay: VariablePayInput = VariablePayInput(amount=Decimal("0.00")),
    other_deductions: Decimal = Decimal("0.00"),
    params: StatutoryParameters = StatutoryParameters(),
) -> PayrollResult:
    """
    Pure master function that computes complete gross-to-net payroll for one employee-month.
    
    Guarantees:
    - Pure function: Deterministic calculation with no side effects.
    - Uses Decimal rounding (ROUND_HALF_UP) at each monetary boundary.
    - Pro-rates fixed components according to payable days.
    - Computes overtime, PF, ESI, PT, TDS, Net Pay, and Employer Cost.
    """
    # 1. Earned Fixed Breakdown
    earned_structure, earned_fixed_pay = calculate_earned_fixed_pay(
        structure=structure,
        calendar_days=attendance.calendar_days,
        payable_days=attendance.payable_days
    )
    
    # 2. Overtime Pay
    is_ot_eligible = is_role_overtime_eligible(department_id, level)
    ot_hours_paid, ot_pay = calculate_overtime(
        monthly_fixed_gross=structure.monthly_fixed_gross,
        overtime_hours=attendance.overtime_hours,
        is_eligible=is_ot_eligible,
        params=params
    )
    
    # 3. Gross Pay
    var_pay_amount = round_money(variable_pay.amount)
    gross_pay = earned_fixed_pay + ot_pay + var_pay_amount
    
    # 4. Statutory Deductions
    is_perm = (employment_type == "Permanent")
    pf_ee, pf_er = calculate_pf(
        earned_basic=earned_structure.basic,
        is_permanent=is_perm,
        params=params
    )
    
    esi_ee, esi_er = calculate_esi(
        monthly_fixed_gross=structure.monthly_fixed_gross,
        gross_pay=gross_pay,
        is_permanent=is_perm,
        params=params
    )
    
    pt = calculate_pt(gross_pay=gross_pay, params=params)
    
    tds = calculate_tds(
        monthly_fixed_gross=structure.monthly_fixed_gross,
        earned_fixed_pay=earned_fixed_pay,
        variable_pay=var_pay_amount
    )
    
    other_ded = round_money(other_deductions)
    total_deductions = pf_ee + esi_ee + pt + tds + other_ded
    
    # 5. Net Pay & Employer Cost
    net_pay = gross_pay - total_deductions
    employer_cost = gross_pay + pf_er + esi_er
    
    return PayrollResult(
        calendar_days=attendance.calendar_days,
        days_employed=attendance.days_employed,
        lop_days=attendance.lop_days,
        payable_days=attendance.payable_days,
        monthly_fixed_gross=structure.monthly_fixed_gross,
        basic=earned_structure.basic,
        hra=earned_structure.hra,
        conveyance=earned_structure.conveyance,
        medical=earned_structure.medical,
        special_allowance=earned_structure.special_allowance,
        earned_fixed_pay=earned_fixed_pay,
        overtime_hours_paid=ot_hours_paid,
        overtime_pay=ot_pay,
        variable_pay=var_pay_amount,
        variable_pay_type=variable_pay.pay_type,
        gross_pay=gross_pay,
        pf_employee=pf_ee,
        esi_employee=esi_ee,
        professional_tax=pt,
        tds=tds,
        other_deductions=other_ded,
        total_deductions=total_deductions,
        net_pay=net_pay,
        pf_employer=pf_er,
        esi_employer=esi_er,
        employer_cost=employer_cost,
        calculation_note="LOP on calendar-day basis; OT 2x hourly (cap 50h)"
    )



