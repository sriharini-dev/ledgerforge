"""create_tax_and_statutory_tables

Revision ID: d5e8f91a2b3c
Revises: 165c1f99746a
Create Date: 2026-11-06 12:25:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from decimal import Decimal


# revision identifiers, used by Alembic.
revision: str = 'd5e8f91a2b3c'
down_revision: Union[str, Sequence[str], None] = '165c1f99746a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Tax Parameters
    op.create_table(
        'tax_parameters',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('financial_year', sa.String(length=10), nullable=False, default='2024-2025'),
        sa.Column('regime', sa.String(length=20), nullable=False, default='NEW'),
        sa.Column('standard_deduction', sa.Numeric(precision=12, scale=2), nullable=False, default=Decimal('75000.00')),
        sa.Column('rebate_threshold', sa.Numeric(precision=12, scale=2), nullable=False, default=Decimal('1200000.00')),
        sa.Column('cess_rate', sa.Numeric(precision=6, scale=4), nullable=False, default=Decimal('0.0400')),
        sa.Column('is_active', sa.Boolean(), nullable=False, default=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_tax_parameters'))
    )
    with op.batch_alter_table('tax_parameters', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_tax_parameters_financial_year'), ['financial_year'], unique=False)
        batch_op.create_index(batch_op.f('ix_tax_parameters_regime'), ['regime'], unique=False)

    # 2. Tax Slabs
    op.create_table(
        'tax_slabs',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('financial_year', sa.String(length=10), nullable=False, default='2024-2025'),
        sa.Column('regime', sa.String(length=20), nullable=False, default='NEW'),
        sa.Column('slab_order', sa.Integer(), nullable=False, default=1),
        sa.Column('from_amount', sa.Numeric(precision=14, scale=2), nullable=False, default=Decimal('0.00')),
        sa.Column('to_amount', sa.Numeric(precision=14, scale=2), nullable=True),
        sa.Column('rate', sa.Numeric(precision=6, scale=4), nullable=False, default=Decimal('0.0000')),
        sa.Column('is_active', sa.Boolean(), nullable=False, default=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_tax_slabs'))
    )
    with op.batch_alter_table('tax_slabs', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_tax_slabs_financial_year'), ['financial_year'], unique=False)
        batch_op.create_index(batch_op.f('ix_tax_slabs_regime'), ['regime'], unique=False)

    # 3. Statutory Rates
    op.create_table(
        'statutory_rates',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('financial_year', sa.String(length=10), nullable=False, default='2024-2025'),
        sa.Column('pf_employee_rate', sa.Numeric(precision=5, scale=2), nullable=False, default=Decimal('12.00')),
        sa.Column('pf_employer_rate', sa.Numeric(precision=5, scale=2), nullable=False, default=Decimal('12.00')),
        sa.Column('pf_wage_ceiling', sa.Numeric(precision=12, scale=2), nullable=False, default=Decimal('15000.00')),
        sa.Column('esi_employee_rate', sa.Numeric(precision=5, scale=2), nullable=False, default=Decimal('0.75')),
        sa.Column('esi_employer_rate', sa.Numeric(precision=5, scale=2), nullable=False, default=Decimal('3.25')),
        sa.Column('esi_wage_limit', sa.Numeric(precision=12, scale=2), nullable=False, default=Decimal('21000.00')),
        sa.Column('pt_monthly', sa.Numeric(precision=10, scale=2), nullable=False, default=Decimal('200.00')),
        sa.Column('pt_gross_threshold', sa.Numeric(precision=12, scale=2), nullable=False, default=Decimal('25000.00')),
        sa.Column('ot_multiplier', sa.Numeric(precision=4, scale=2), nullable=False, default=Decimal('2.00')),
        sa.Column('ot_monthly_cap_hours', sa.Numeric(precision=5, scale=2), nullable=False, default=Decimal('50.00')),
        sa.Column('working_hours_per_month', sa.Numeric(precision=6, scale=2), nullable=False, default=Decimal('208.00')),
        sa.Column('is_active', sa.Boolean(), nullable=False, default=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_statutory_rates'))
    )
    with op.batch_alter_table('statutory_rates', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_statutory_rates_financial_year'), ['financial_year'], unique=False)


def downgrade() -> None:
    op.drop_table('statutory_rates')
    op.drop_table('tax_slabs')
    op.drop_table('tax_parameters')
