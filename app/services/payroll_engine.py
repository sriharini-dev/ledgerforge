
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional, Dict, Any
from dataclasses import dataclass
from datetime import date



TWO_PLACES = Decimal("0.01")


def to_decimal(value: Any) -> Decimal:
    if value is None:
        return Decimal("0.00")
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def round_money(amount: Decimal) -> Decimal:
    return amount.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)



@dataclass(frozen=True)
class MonthlyAttendanceInput:
    calendar_days: int
    days_employed: int
    lop_days: Decimal
    payable_days: Decimal
    overtime_hours: Decimal
    is_overtime_eligible: bool


@dataclass(frozen=True)
class FixedSalaryStructure:
    monthly_fixed_gross: Decimal
    basic: Decimal
    hra: Decimal
    conveyance: Decimal
    medical: Decimal
    special_allowance: Decimal


@dataclass(frozen=True)
class VariablePayInput:
    amount: Decimal
    pay_type: Optional[str] = None


@dataclass(frozen=True)
class StatutoryParameters:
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
    calendar_days: int
    days_employed: int
    lop_days: Decimal
    payable_days: Decimal
    
    monthly_fixed_gross: Decimal
    basic: Decimal
    hra: Decimal
    conveyance: Decimal
    medical: Decimal
    special_allowance: Decimal
    
    earned_fixed_pay: Decimal
    overtime_hours_paid: Decimal
    overtime_pay: Decimal
    variable_pay: Decimal
    variable_pay_type: Optional[str]
    gross_pay: Decimal
    
    pf_employee: Decimal
    esi_employee: Decimal
    professional_tax: Decimal
    tds: Decimal
    other_deductions: Decimal
    total_deductions: Decimal
    
    net_pay: Decimal
    
    pf_employer: Decimal
    esi_employer: Decimal
    employer_cost: Decimal
    
    calculation_note: str



OVERTIME_ELIGIBLE_DEPARTMENTS = {"D06", "D07", "D08", "D09"}
OVERTIME_ELIGIBLE_LEVELS = {1, 2}


def is_role_overtime_eligible(department_id: str, level: int) -> bool:
    return (department_id in OVERTIME_ELIGIBLE_DEPARTMENTS) and (level in OVERTIME_ELIGIBLE_LEVELS)


def calculate_component_earned(
    monthly_amount: Decimal,
    calendar_days: int,
    payable_days: Decimal
) -> Decimal:
    if calendar_days <= 0 or payable_days <= Decimal("0"):
        return Decimal("0.00")
    
    earned = (monthly_amount * payable_days) / Decimal(str(calendar_days))
    return round_money(earned)


def calculate_earned_fixed_pay(
    structure: FixedSalaryStructure,
    calendar_days: int,
    payable_days: Decimal
) -> tuple[FixedSalaryStructure, Decimal]:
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
    if not is_eligible or overtime_hours <= Decimal("0"):
        return Decimal("0.0"), Decimal("0.00")
    
    capped_hours = min(overtime_hours, params.ot_monthly_cap_hours)
    
    ot_pay = (capped_hours * monthly_fixed_gross * params.ot_multiplier) / params.working_hours_per_month
    return round_money(capped_hours), round_money(ot_pay)



@dataclass(frozen=True)
class TaxConfiguration:
    standard_deduction: Decimal = Decimal("75000.00")
    rebate_threshold: Decimal = Decimal("1200000.00")
    cess_rate: Decimal = Decimal("0.0400")  # 4% health & education cess
    slabs: tuple[tuple[Decimal, Optional[Decimal], Decimal], ...] = (
        (Decimal("400000.00"), Decimal("800000.00"), Decimal("0.05")),
        (Decimal("800000.00"), Decimal("1200000.00"), Decimal("0.10")),
        (Decimal("1200000.00"), Decimal("1600000.00"), Decimal("0.15")),
        (Decimal("1600000.00"), Decimal("2000000.00"), Decimal("0.20")),
        (Decimal("2000000.00"), Decimal("2400000.00"), Decimal("0.25")),
        (Decimal("2400000.00"), None, Decimal("0.30")),
    )


DEFAULT_TAX_CONFIG = TaxConfiguration()

TAX_SLABS_NEW_REGIME = list(DEFAULT_TAX_CONFIG.slabs)
STANDARD_DEDUCTION = DEFAULT_TAX_CONFIG.standard_deduction
REBATE_THRESHOLD_TAXABLE = DEFAULT_TAX_CONFIG.rebate_threshold
HEALTH_EDUCATION_CESS_RATE = Decimal("1.04")  # 4% cess backwards compatibility


def load_tax_configuration(
    session: Optional[Any] = None,
    financial_year: str = "2024-2025",
    regime: str = "NEW"
) -> TaxConfiguration:
    """
    Loads active tax parameters and progressive tax slabs from database.
    Falls back to baseline defaults if session is None or empty.
    """
    if session is None:
        return DEFAULT_TAX_CONFIG
    
    try:
        from app.models.tax_parameters import TaxParameter
        from app.models.tax_slabs import TaxSlab

        param = (
            session.query(TaxParameter)
            .filter(
                TaxParameter.financial_year == financial_year,
                TaxParameter.regime == regime,
                TaxParameter.is_active == True,
            )
            .first()
        )
        slabs_query = (
            session.query(TaxSlab)
            .filter(
                TaxSlab.financial_year == financial_year,
                TaxSlab.regime == regime,
                TaxSlab.is_active == True,
            )
            .order_by(TaxSlab.slab_order)
            .all()
        )

        std_ded = param.standard_deduction if param else DEFAULT_TAX_CONFIG.standard_deduction
        rebate = param.rebate_threshold if param else DEFAULT_TAX_CONFIG.rebate_threshold
        cess = param.cess_rate if param else DEFAULT_TAX_CONFIG.cess_rate

        if slabs_query:
            slab_tuples = []
            for s in slabs_query:
                if to_decimal(s.rate) > Decimal("0.00"):
                    slab_tuples.append((
                        to_decimal(s.from_amount),
                        to_decimal(s.to_amount) if s.to_amount is not None else None,
                        to_decimal(s.rate),
                    ))
            slabs = tuple(slab_tuples)
        else:
            slabs = DEFAULT_TAX_CONFIG.slabs

        return TaxConfiguration(
            standard_deduction=to_decimal(std_ded),
            rebate_threshold=to_decimal(rebate),
            cess_rate=to_decimal(cess),
            slabs=slabs,
        )
    except Exception:
        return DEFAULT_TAX_CONFIG


def load_statutory_parameters(
    session: Optional[Any] = None,
    financial_year: str = "2024-2025"
) -> StatutoryParameters:
    """
    Loads statutory PF, ESI, and PT rates from database.
    Falls back to default StatutoryParameters if session is None or empty.
    """
    if session is None:
        return StatutoryParameters()
    try:
        from app.models.statutory_rates import StatutoryRate

        rate_rec = (
            session.query(StatutoryRate)
            .filter(
                StatutoryRate.financial_year == financial_year,
                StatutoryRate.is_active == True,
            )
            .first()
        )
        if not rate_rec:
            return StatutoryParameters()

        return StatutoryParameters(
            pf_employee_rate=to_decimal(rate_rec.pf_employee_rate),
            pf_employer_rate=to_decimal(rate_rec.pf_employer_rate),
            pf_wage_ceiling=to_decimal(rate_rec.pf_wage_ceiling),
            esi_employee_rate=to_decimal(rate_rec.esi_employee_rate),
            esi_employer_rate=to_decimal(rate_rec.esi_employer_rate),
            esi_wage_limit=to_decimal(rate_rec.esi_wage_limit),
            pt_monthly=to_decimal(rate_rec.pt_monthly),
            pt_gross_threshold=to_decimal(rate_rec.pt_gross_threshold),
            ot_multiplier=to_decimal(rate_rec.ot_multiplier),
            ot_monthly_cap_hours=to_decimal(rate_rec.ot_monthly_cap_hours),
            working_hours_per_month=to_decimal(rate_rec.working_hours_per_month),
        )
    except Exception:
        return StatutoryParameters()


def calculate_pf(
    earned_basic: Decimal,
    is_permanent: bool = True,
    params: StatutoryParameters = StatutoryParameters()
) -> tuple[Decimal, Decimal]:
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
    if gross_pay >= params.pt_gross_threshold:
        return params.pt_monthly
    return Decimal("0.00")


def compute_annual_tax(
    gross_income: Decimal,
    tax_config: Optional[TaxConfiguration] = None
) -> Decimal:
    cfg = tax_config or DEFAULT_TAX_CONFIG
    taxable_income = max(Decimal("0.00"), gross_income - cfg.standard_deduction)
    
    if taxable_income <= cfg.rebate_threshold:
        return Decimal("0.00")
    
    slab_tax = Decimal("0.00")
    for lower, upper, rate in cfg.slabs:
        if taxable_income > lower:
            taxable_in_bracket = (min(taxable_income, upper) if upper else taxable_income) - lower
            slab_tax += taxable_in_bracket * rate
    
    excess_income = taxable_income - cfg.rebate_threshold
    if slab_tax > excess_income:
        slab_tax = excess_income
        
    cess_factor = Decimal("1.00") + cfg.cess_rate
    return slab_tax * cess_factor


def calculate_tds(
    monthly_fixed_gross: Decimal,
    earned_fixed_pay: Decimal,
    variable_pay: Decimal = Decimal("0.00"),
    tax_config: Optional[TaxConfiguration] = None
) -> Decimal:
    annual_gross = monthly_fixed_gross * Decimal("12")
    base_annual_tax = compute_annual_tax(annual_gross, tax_config=tax_config)
    
    if annual_gross > Decimal("0.00"):
        effective_rate = base_annual_tax / annual_gross
    else:
        effective_rate = Decimal("0.00")
        
    monthly_base_tds = earned_fixed_pay * effective_rate
    
    bonus_tax = Decimal("0.00")
    if variable_pay > Decimal("0.00"):
        tax_with_bonus = compute_annual_tax(annual_gross + variable_pay, tax_config=tax_config)
        bonus_tax = tax_with_bonus - base_annual_tax
        
    return round_money(monthly_base_tds) + round_money(bonus_tax)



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
    tax_config: Optional[TaxConfiguration] = None,
) -> PayrollResult:
    earned_structure, earned_fixed_pay = calculate_earned_fixed_pay(
        structure=structure,
        calendar_days=attendance.calendar_days,
        payable_days=attendance.payable_days
    )
    
    is_ot_eligible = is_role_overtime_eligible(department_id, level)
    ot_hours_paid, ot_pay = calculate_overtime(
        monthly_fixed_gross=structure.monthly_fixed_gross,
        overtime_hours=attendance.overtime_hours,
        is_eligible=is_ot_eligible,
        params=params
    )
    
    var_pay_amount = round_money(variable_pay.amount)
    gross_pay = earned_fixed_pay + ot_pay + var_pay_amount
    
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
        variable_pay=var_pay_amount,
        tax_config=tax_config
    )
    
    other_ded = round_money(other_deductions)
    total_deductions = pf_ee + esi_ee + pt + tds + other_ded
    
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



