"""
Unit and Integration Tests for Configurable Tax & Statutory Rules (LF-14: Step 2)
================================================================================
Verifies that tax slabs, parameters, and statutory rates are read from data,
can be changed dynamically, and compute correct monthly and annual taxes.
"""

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
    """Verifies that active tax configuration is successfully loaded from DB tables."""
    config = load_tax_configuration(db_session, financial_year="2024-2025", regime="NEW")
    assert config.standard_deduction == Decimal("75000.00")
    assert config.rebate_threshold == Decimal("1200000.00")
    assert config.cess_rate == Decimal("0.0400")
    assert len(config.slabs) == 6


def test_load_statutory_parameters_from_database(db_session):
    """Verifies that statutory rates (PF, ESI, PT) are loaded from DB tables."""
    params = load_statutory_parameters(db_session, financial_year="2024-2025")
    assert params.pf_employee_rate == Decimal("12.00")
    assert params.pf_wage_ceiling == Decimal("15000.00")
    assert params.esi_employee_rate == Decimal("0.75")
    assert params.esi_wage_limit == Decimal("21000.00")
    assert params.pt_monthly == Decimal("200.00")


def test_tax_calculation_matches_with_db_config(db_session):
    """
    Gross = 15,00,000
    Taxable = 15,00,000 - 75,000 = 14,25,000
    Slab tax:
      4L - 8L (4L @ 5%) = 20,000
      8L - 12L (4L @ 10%) = 40,000
      12L - 14.25L (2.25L @ 15%) = 33,750
      Total slab tax = 93,750
      With 4% cess (1.04) = 97,500.00
    """
    config = load_tax_configuration(db_session)
    annual_tax = compute_annual_tax(Decimal("1500000.00"), tax_config=config)
    assert annual_tax == Decimal("97500.00")

    # Monthly TDS = 97,500 / 12 = 8,125.00
    monthly_tds = calculate_tds(
        monthly_fixed_gross=Decimal("125000.00"),
        earned_fixed_pay=Decimal("125000.00"),
        tax_config=config
    )
    assert monthly_tds == Decimal("8125.00")


def test_changing_slab_rate_changes_tax():
    """
    Checklist Requirement: Changing a slab changes tax on a rerun.
    Simulate changing 4L-8L slab from 5% to 10%:
    Slab tax increases by 4,00,000 * 0.05 = 20,000.
    Total slab tax = 93,750 + 20,000 = 1,13,750.
    With 4% cess = 1,13,750 * 1.04 = 1,18,300.00.
    Monthly TDS changes from 8,125.00 to 9,858.33.
    """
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
    """Taxable income <= 12,00,000 has 0 tax under Section 87A rebate."""
    gross = Decimal("1200000.00")  # Taxable = 11,25,000 <= 12L
    assert compute_annual_tax(gross) == Decimal("0.00")
    assert calculate_tds(Decimal("100000.00"), Decimal("100000.00")) == Decimal("0.00")
