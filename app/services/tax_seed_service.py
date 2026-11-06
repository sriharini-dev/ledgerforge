from decimal import Decimal
from sqlalchemy.orm import Session
from app.models.tax_parameters import TaxParameter
from app.models.tax_slabs import TaxSlab
from app.models.statutory_rates import StatutoryRate


def seed_tax_and_statutory_defaults(session: Session) -> None:
    """
    Seeds the baseline configurable rules for FY 2024-2025 New Tax Regime and Statutory Rates.
    Idempotent: Only seeds if tables are empty.
    """
    # 1. Tax Parameters
    if session.query(TaxParameter).count() == 0:
        param = TaxParameter(
            financial_year="2024-2025",
            regime="NEW",
            standard_deduction=Decimal("75000.00"),
            rebate_threshold=Decimal("1200000.00"),
            cess_rate=Decimal("0.0400"),
            is_active=True,
        )
        session.add(param)

    # 2. Tax Slabs
    if session.query(TaxSlab).count() == 0:
        slabs = [
            TaxSlab(financial_year="2024-2025", regime="NEW", slab_order=1, from_amount=Decimal("0.00"), to_amount=Decimal("400000.00"), rate=Decimal("0.0000")),
            TaxSlab(financial_year="2024-2025", regime="NEW", slab_order=2, from_amount=Decimal("400000.00"), to_amount=Decimal("800000.00"), rate=Decimal("0.0500")),
            TaxSlab(financial_year="2024-2025", regime="NEW", slab_order=3, from_amount=Decimal("800000.00"), to_amount=Decimal("1200000.00"), rate=Decimal("0.1000")),
            TaxSlab(financial_year="2024-2025", regime="NEW", slab_order=4, from_amount=Decimal("1200000.00"), to_amount=Decimal("1600000.00"), rate=Decimal("0.1500")),
            TaxSlab(financial_year="2024-2025", regime="NEW", slab_order=5, from_amount=Decimal("1600000.00"), to_amount=Decimal("2000000.00"), rate=Decimal("0.2000")),
            TaxSlab(financial_year="2024-2025", regime="NEW", slab_order=6, from_amount=Decimal("2000000.00"), to_amount=Decimal("2400000.00"), rate=Decimal("0.2500")),
            TaxSlab(financial_year="2024-2025", regime="NEW", slab_order=7, from_amount=Decimal("2400000.00"), to_amount=None, rate=Decimal("0.3000")),
        ]
        session.add_all(slabs)

    # 3. Statutory Rates
    if session.query(StatutoryRate).count() == 0:
        rates = StatutoryRate(
            financial_year="2024-2025",
            pf_employee_rate=Decimal("12.00"),
            pf_employer_rate=Decimal("12.00"),
            pf_wage_ceiling=Decimal("15000.00"),
            esi_employee_rate=Decimal("0.75"),
            esi_employer_rate=Decimal("3.25"),
            esi_wage_limit=Decimal("21000.00"),
            pt_monthly=Decimal("200.00"),
            pt_gross_threshold=Decimal("25000.00"),
            ot_multiplier=Decimal("2.00"),
            ot_monthly_cap_hours=Decimal("50.00"),
            working_hours_per_month=Decimal("208.00"),
            is_active=True,
        )
        session.add(rates)

    session.commit()
