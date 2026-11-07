
from decimal import Decimal
import pytest

from app.database import DatabaseSessionFactory
from app.models.tax_parameters import TaxParameter
from app.models.tax_slabs import TaxSlab
from app.models.statutory_rates import StatutoryRate
from app.services.payroll_engine import (
    TaxConfiguration,
    load_tax_configuration,
    load_statutory_parameters,
    compute_annual_tax,
    calculate_tds,
    calculate_employee_month,
    FixedSalaryStructure,
    MonthlyAttendanceInput,
    VariablePayInput,
    DEFAULT_TAX_CONFIG,
)

@pytest.fixture
def db_session():
    session = DatabaseSessionFactory()
    try:
        yield session
    finally:
        session.close()

def test_load_tax_configuration_from_database(db_session):
    config = load_tax_configuration(db_session, financial_year="2024-2025", regime="NEW")
    assert config.standard_deduction == Decimal("75000.00")
    assert config.rebate_threshold == Decimal("1200000.00")
    assert config.cess_rate == Decimal("0.0400")
    assert len(config.slabs) == 6

def test_load_statutory_parameters_from_database(db_session):
    params = load_statutory_parameters(db_session, financial_year="2024-2025")
    assert params.pf_employee_rate == Decimal("12.00")
    assert params.pf_wage_ceiling == Decimal("15000.00")
    assert params.esi_employee_rate == Decimal("0.75")
    assert params.esi_wage_limit == Decimal("21000.00")
    assert params.pt_monthly == Decimal("200.00")

def test_tax_calculation_matches_with_db_config(db_session):
    config = load_tax_configuration(db_session)
    annual_tax = compute_annual_tax(Decimal("1500000.00"), tax_config=config)
    assert annual_tax == Decimal("97500.00")

    monthly_tds = calculate_tds(
        monthly_fixed_gross=Decimal("125000.00"),
        earned_fixed_pay=Decimal("125000.00"),
        tax_config=config
    )
    assert monthly_tds == Decimal("8125.00")

def test_changing_slab_rate_changes_tax():
    custom_slabs = (
        (Decimal("400000.00"), Decimal("800000.00"), Decimal("0.10")),  # Changed to 10%
        (Decimal("800000.00"), Decimal("1200000.00"), Decimal("0.10")),
        (Decimal("1200000.00"), Decimal("1600000.00"), Decimal("0.15")),
        (Decimal("1600000.00"), Decimal("2000000.00"), Decimal("0.20")),
        (Decimal("2000000.00"), Decimal("2400000.00"), Decimal("0.25")),
        (Decimal("2400000.00"), None, Decimal("0.30")),
    )
    custom_cfg = TaxConfiguration(slabs=custom_slabs)

    baseline_tax = compute_annual_tax(Decimal("1500000.00"), tax_config=DEFAULT_TAX_CONFIG)
    modified_tax = compute_annual_tax(Decimal("1500000.00"), tax_config=custom_cfg)

    assert baseline_tax == Decimal("97500.00")
    assert modified_tax == Decimal("118300.00")
    assert modified_tax > baseline_tax

def test_rebate_exemption_below_threshold():
    gross = Decimal("1200000.00")  # Taxable = 11,25,000 <= 12L
    assert compute_annual_tax(gross) == Decimal("0.00")
    assert calculate_tds(Decimal("100000.00"), Decimal("100000.00")) == Decimal("0.00")
