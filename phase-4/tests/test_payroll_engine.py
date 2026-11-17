"""
Unit Tests for Payroll Calculation Engine (LF-07: The Heart of the Company)
===========================================================================
Tests each payroll rule in plain English, demonstrates floating-point precision
issues vs Decimal, and verifies calculations against 5 real hand-verified rows
from the official `payroll_items.csv` dataset.
"""

from decimal import Decimal
import pytest

from app.services.payroll_engine import (
    to_decimal,
    round_money,
    is_role_overtime_eligible,
    calculate_component_earned,
    calculate_earned_fixed_pay,
    calculate_overtime,
    calculate_pf,
    calculate_esi,
    calculate_pt,
    compute_annual_tax,
    calculate_tds,
    calculate_employee_month,
    FixedSalaryStructure,
    MonthlyAttendanceInput,
    VariablePayInput,
    StatutoryParameters,
)


# ==============================================================================
# Rule 1: Float Precision vs Decimal (Think for Yourself demonstration)
# ==============================================================================

def test_why_float_fails_for_money_and_decimal_fixes_it():
    """
    Plain English Rule:
    In binary floating-point arithmetic (IEEE 754), 0.1 + 0.2 != 0.3 because
    decimal fractions cannot be represented exactly in binary powers of 2.
    Python `decimal.Decimal` guarantees exact base-10 arithmetic.
    """
    # 1. Native float drift
    float_sum = 0.1 + 0.2
    assert float_sum != 0.3
    assert str(float_sum) == "0.30000000000000004"
    
    # 2. Decimal exactness
    decimal_sum = Decimal("0.1") + Decimal("0.2")
    assert decimal_sum == Decimal("0.3")
    assert round_money(decimal_sum) == Decimal("0.30")


# ==============================================================================
# Rule 2: Loss of Pay (LOP) Pro-rating
# ==============================================================================

def test_loss_of_pay_calendar_day_basis():
    """
    Plain English Rule:
    Loss of pay is charged strictly per calendar day of the month:
    Earned = round_half_up(Monthly Fixed * Payable Days / Calendar Days).
    """
    monthly_amount = Decimal("30000.00")
    calendar_days = 30
    payable_days = Decimal("28.0")  # 2 LOP days
    
    earned = calculate_component_earned(monthly_amount, calendar_days, payable_days)
    # 30,000 * 28 / 30 = 28,000.00
    assert earned == Decimal("28000.00")


# ==============================================================================
# Rule 3: Overtime Pay (2x Hourly, 50-hour cap, eligible roles only)
# ==============================================================================

def test_overtime_eligibility_and_50h_cap():
    """
    Plain English Rule:
    - Only levels 1-2 in Support (D06), HR (D07), Finance (D08), Operations (D09) qualify.
    - Rate is 2x the 208-hour hourly divisor.
    - Capped at maximum 50 hours per month.
    """
    # Eligibility checks
    assert is_role_overtime_eligible(department_id="D07", level=1) is True
    assert is_role_overtime_eligible(department_id="D01", level=1) is False  # Engineering not eligible
    assert is_role_overtime_eligible(department_id="D08", level=3) is False  # Level 3 not eligible
    
    # 50-hour cap test
    monthly_gross = Decimal("20800.00")  # Hourly rate = 20800 / 208 = 100, 2x = 200/hr
    hours_worked = Decimal("65.0")  # Worked 65h, capped at 50h
    
    hours_paid, ot_pay = calculate_overtime(
        monthly_fixed_gross=monthly_gross,
        overtime_hours=hours_worked,
        is_eligible=True
    )
    assert hours_paid == Decimal("50.00")
    assert ot_pay == Decimal("10000.00")  # 50 * 200


# ==============================================================================
# Rule 4: Provident Fund (12% of basic, 15k ceiling, Permanent only)
# ==============================================================================

def test_pf_ceiling_and_contractor_exemption():
    """
    Plain English Rule:
    PF is 12% of earned basic, capped at basic ceiling of ₹15,000.
    Contract / non-permanent employees have zero PF.
    """
    # High earner (Basic = 50,000 > 15,000)
    pf_ee, pf_er = calculate_pf(earned_basic=Decimal("50000.00"), is_permanent=True)
    assert pf_ee == Decimal("1800.00")  # 15,000 * 12%
    assert pf_er == Decimal("1800.00")
    
    # Low earner (Basic = 10,000 <= 15,000)
    pf_ee_low, pf_er_low = calculate_pf(earned_basic=Decimal("10000.00"), is_permanent=True)
    assert pf_ee_low == Decimal("1200.00")  # 10,000 * 12%
    
    # Fixed-Term Contractor
    pf_ee_contract, _ = calculate_pf(earned_basic=Decimal("10000.00"), is_permanent=False)
    assert pf_ee_contract == Decimal("0.00")


# ==============================================================================
# Rule 5: ESI (Wage limit 21,000, 0.75% / 3.25%)
# ==============================================================================

def test_esi_threshold_rule():
    """
    Plain English Rule:
    ESI applies ONLY if monthly fixed gross is at or below ₹21,000.
    Employee pays 0.75% of Gross Pay; Employer pays 3.25% of Gross Pay.
    """
    # Ineligible (Monthly Fixed Gross = 25,000 > 21,000)
    esi_ee, esi_er = calculate_esi(
        monthly_fixed_gross=Decimal("25000.00"),
        gross_pay=Decimal("25000.00"),
        is_permanent=True
    )
    assert esi_ee == Decimal("0.00")
    assert esi_er == Decimal("0.00")
    
    # Eligible (Monthly Fixed Gross = 20,000 <= 21,000)
    esi_ee_elig, esi_er_elig = calculate_esi(
        monthly_fixed_gross=Decimal("20000.00"),
        gross_pay=Decimal("20000.00"),
        is_permanent=True
    )
    assert esi_ee_elig == Decimal("150.00")  # 20,000 * 0.75%
    assert esi_er_elig == Decimal("650.00")  # 20,000 * 3.25%


# ==============================================================================
# Rule 6: Professional Tax (₹200 for Gross >= 25,000)
# ==============================================================================

def test_professional_tax_threshold():
    """
    Plain English Rule:
    Monthly Gross Pay >= ₹25,000 incurs flat ₹200. Below ₹25,000 is ₹0.
    """
    assert calculate_pt(Decimal("24999.00")) == Decimal("0.00")
    assert calculate_pt(Decimal("25000.00")) == Decimal("200.00")
    assert calculate_pt(Decimal("150000.00")) == Decimal("200.00")


# ==============================================================================
# Hand-Checked Verification 1: EMP-0002 (High earner with April Bonus)
# ==============================================================================

def test_hand_checked_emp_0002_high_earner_bonus():
    """
    Official Row PI-000001 (EMP-0002, PR-2025-04):
    Permanent, Level 4 Finance & Accounts.
    Monthly Fixed: 144,460. Performance Bonus: 34,670.40.
    """
    structure = FixedSalaryStructure(
        monthly_fixed_gross=Decimal("144460.00"),
        basic=Decimal("57784.00"),
        hra=Decimal("28892.00"),
        conveyance=Decimal("1600.00"),
        medical=Decimal("1250.00"),
        special_allowance=Decimal("54934.00")
    )
    attendance = MonthlyAttendanceInput(
        calendar_days=30,
        days_employed=30,
        lop_days=Decimal("0.0"),
        payable_days=Decimal("30.0"),
        overtime_hours=Decimal("0.0"),
        is_overtime_eligible=False
    )
    variable_pay = VariablePayInput(
        amount=Decimal("34670.40"),
        pay_type="Performance Bonus"
    )
    
    result = calculate_employee_month(
        employee_id="EMP-0002",
        department_id="D08",
        role_id="R047",
        employment_type="Permanent",
        level=4,
        structure=structure,
        attendance=attendance,
        variable_pay=variable_pay
    )
    
    assert result.earned_fixed_pay == Decimal("144460.00")
    assert result.overtime_pay == Decimal("0.00")
    assert result.gross_pay == Decimal("179130.40")
    assert result.pf_employee == Decimal("1800.00")
    assert result.esi_employee == Decimal("0.00")
    assert result.professional_tax == Decimal("200.00")
    assert result.tds == Decimal("18625.79")
    assert result.total_deductions == Decimal("20625.79")
    assert result.net_pay == Decimal("158504.61")
    assert result.employer_cost == Decimal("180930.40")


# ==============================================================================
# Hand-Checked Verification 2: EMP-0011 (LOP + Overtime earner)
# ==============================================================================

def test_hand_checked_emp_0011_lop_and_overtime():
    """
    Official Row (EMP-0011, PR-2025-04):
    Permanent, Level 1 HR.
    Monthly Fixed: 24,041. LOP: 0.5 day (payable 29.5/30).
    OT Hours: 1.5. Variable Bonus: 12,982.14.
    """
    structure = FixedSalaryStructure(
        monthly_fixed_gross=Decimal("24041.00"),
        basic=Decimal("9616.00"),
        hra=Decimal("4808.00"),
        conveyance=Decimal("1600.00"),
        medical=Decimal("1250.00"),
        special_allowance=Decimal("6767.00")
    )
    attendance = MonthlyAttendanceInput(
        calendar_days=30,
        days_employed=30,
        lop_days=Decimal("0.5"),
        payable_days=Decimal("29.5"),
        overtime_hours=Decimal("1.5"),
        is_overtime_eligible=True
    )
    variable_pay = VariablePayInput(
        amount=Decimal("12982.14"),
        pay_type="Performance Bonus"
    )
    
    result = calculate_employee_month(
        employee_id="EMP-0011",
        department_id="D07",
        role_id="R038",
        employment_type="Permanent",
        level=1,
        structure=structure,
        attendance=attendance,
        variable_pay=variable_pay
    )
    
    assert result.basic == Decimal("9455.73")
    assert result.earned_fixed_pay == Decimal("23640.32")
    assert result.overtime_hours_paid == Decimal("1.50")
    assert result.overtime_pay == Decimal("346.75")
    assert result.gross_pay == Decimal("36969.21")
    assert result.pf_employee == Decimal("1134.69")
    assert result.esi_employee == Decimal("0.00")
    assert result.professional_tax == Decimal("200.00")
    assert result.tds == Decimal("0.00")
    assert result.total_deductions == Decimal("1334.69")
    assert result.net_pay == Decimal("35634.52")
    assert result.employer_cost == Decimal("38103.90")


# ==============================================================================
# Hand-Checked Verification 3: EMP-0012 (Moderate standard earner)
# ==============================================================================

def test_hand_checked_emp_0012_moderate_regular():
    """
    Official Row (EMP-0012, PR-2025-04):
    Permanent, Level 2 Engineering.
    Monthly Fixed: 53,915. No LOP, No Overtime, No Bonus.
    """
    structure = FixedSalaryStructure(
        monthly_fixed_gross=Decimal("53915.00"),
        basic=Decimal("21566.00"),
        hra=Decimal("10783.00"),
        conveyance=Decimal("1600.00"),
        medical=Decimal("1250.00"),
        special_allowance=Decimal("18716.00")
    )
    attendance = MonthlyAttendanceInput(
        calendar_days=30,
        days_employed=30,
        lop_days=Decimal("0.0"),
        payable_days=Decimal("30.0"),
        overtime_hours=Decimal("0.0"),
        is_overtime_eligible=False
    )
    
    result = calculate_employee_month(
        employee_id="EMP-0012",
        department_id="D01",
        role_id="R003",
        employment_type="Permanent",
        level=2,
        structure=structure,
        attendance=attendance
    )
    
    assert result.earned_fixed_pay == Decimal("53915.00")
    assert result.gross_pay == Decimal("53915.00")
    assert result.pf_employee == Decimal("1800.00")
    assert result.esi_employee == Decimal("0.00")
    assert result.professional_tax == Decimal("200.00")
    assert result.tds == Decimal("0.00")  # Section 87A rebate applies (< 12L)
    assert result.total_deductions == Decimal("2000.00")
    assert result.net_pay == Decimal("51915.00")
    assert result.employer_cost == Decimal("55715.00")


# ==============================================================================
# Hand-Checked Verification 4: EMP-0089 (Fixed-Term Contract employee)
# ==============================================================================

def test_hand_checked_emp_0089_contract_no_statutory():
    """
    Official Row (EMP-0089, PR-2025-04):
    Fixed-Term Contract, Level 1 Customer Support.
    Monthly Fixed: 18,241. Overtime: 4.0h. Bonus: 4,377.84.
    Contract status means PF = 0, ESI = 0, PT = 0 (gross < 25k).
    """
    structure = FixedSalaryStructure(
        monthly_fixed_gross=Decimal("18241.00"),
        basic=Decimal("7296.00"),
        hra=Decimal("3648.00"),
        conveyance=Decimal("800.00"),
        medical=Decimal("0.00"),
        special_allowance=Decimal("6497.00")
    )
    attendance = MonthlyAttendanceInput(
        calendar_days=30,
        days_employed=30,
        lop_days=Decimal("0.0"),
        payable_days=Decimal("30.0"),
        overtime_hours=Decimal("4.0"),
        is_overtime_eligible=True
    )
    variable_pay = VariablePayInput(
        amount=Decimal("4377.84"),
        pay_type="Performance Bonus"
    )
    
    result = calculate_employee_month(
        employee_id="EMP-0089",
        department_id="D06",
        role_id="R033",
        employment_type="Fixed-Term Contract",
        level=1,
        structure=structure,
        attendance=attendance,
        variable_pay=variable_pay
    )
    
    assert result.earned_fixed_pay == Decimal("18241.00")
    assert result.overtime_pay == Decimal("701.58")
    assert result.gross_pay == Decimal("23320.42")
    assert result.pf_employee == Decimal("0.00")
    assert result.esi_employee == Decimal("0.00")
    assert result.professional_tax == Decimal("0.00")
    assert result.tds == Decimal("0.00")
    assert result.total_deductions == Decimal("0.00")
    assert result.net_pay == Decimal("23320.42")
    assert result.employer_cost == Decimal("23320.42")


# ==============================================================================
# Hand-Checked Verification 5: EMP-0131 (Low income, ESI Eligible)
# ==============================================================================

def test_hand_checked_emp_0131_low_income_esi_eligible():
    """
    Official Row (EMP-0131, PR-2025-04):
    Permanent, Level 1 Engineering/Support.
    Monthly Fixed: 19,383 <= 21,000 (ESI Eligible!).
    Overtime: 9.0h. Bonus: 10,466.82. Gross: 31,527.20.
    """
    structure = FixedSalaryStructure(
        monthly_fixed_gross=Decimal("19383.00"),
        basic=Decimal("7753.00"),
        hra=Decimal("3876.00"),
        conveyance=Decimal("800.00"),
        medical=Decimal("0.00"),
        special_allowance=Decimal("6954.00")
    )
    attendance = MonthlyAttendanceInput(
        calendar_days=30,
        days_employed=30,
        lop_days=Decimal("0.0"),
        payable_days=Decimal("30.0"),
        overtime_hours=Decimal("9.0"),
        is_overtime_eligible=True
    )
    variable_pay = VariablePayInput(
        amount=Decimal("10466.82"),
        pay_type="Performance Bonus"
    )
    
    result = calculate_employee_month(
        employee_id="EMP-0131",
        department_id="D06",
        role_id="R033",
        employment_type="Permanent",
        level=1,
        structure=structure,
        attendance=attendance,
        variable_pay=variable_pay
    )
    
    assert result.earned_fixed_pay == Decimal("19383.00")
    assert result.overtime_pay == Decimal("1677.38")
    assert result.gross_pay == Decimal("31527.20")
    assert result.pf_employee == Decimal("930.36")  # 7753 * 12%
    assert result.esi_employee == Decimal("236.45")  # 31,527.20 * 0.75%
    assert result.professional_tax == Decimal("200.00")
    assert result.tds == Decimal("0.00")
    assert result.total_deductions == Decimal("1366.81")
    assert result.net_pay == Decimal("30160.39")
    assert result.pf_employer == Decimal("930.36")
    assert result.esi_employer == Decimal("1024.63")  # 31,527.20 * 3.25%
    assert result.employer_cost == Decimal("33482.19")
