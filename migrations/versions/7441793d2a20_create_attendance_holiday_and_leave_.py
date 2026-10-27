"""Create attendance, holiday, and leave tables.

Phase 2 - Task 6: Database migration for Time & Attendance and Leave Management.

This migration introduces 5 core tables:
1. `holidays`: Declared calendar holidays to exclude from working days and leave deductions.
2. `leave_types`: Master catalogue defining leave categories, quotas, and accrual policies.
3. `attendance`: High-volume punch logs (150,000+ records) tracking daily presence, check-in/out, WFH, and overtime.
4. `leave_balances`: Annual balances and usage tracking per employee and financial year.
5. `leave_requests`: Formal leave applications, tracking lifecycle (PENDING -> APPROVED / REJECTED).

Revision ID: 7441793d2a20
Revises: 8f09525c8d11
Create Date: 2026-10-27 14:42:59.251587
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '7441793d2a20'
down_revision: Union[str, Sequence[str], None] = '8f09525c8d11'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema: Create holiday, leave, and attendance tables."""
    # 1. Table: holidays
    op.create_table(
        'holidays',
        sa.Column('holiday_date', sa.Date(), nullable=False, comment='Exact calendar date of the holiday'),
        sa.Column('holiday_name', sa.String(length=100), nullable=False, comment='Human-readable title of the holiday'),
        sa.Column('holiday_type', sa.String(length=50), nullable=False, comment='Holiday category e.g. Gazetted, Restricted, Regional'),
        sa.Column('weekday', sa.String(length=20), nullable=False, comment='Name of the day of the week, e.g. Monday'),
        sa.Column('falls_on_weekend', sa.String(length=10), nullable=False, comment="Indicates whether the holiday falls on a weekend ('True'/'False')"),
        sa.Column('calendar_note', sa.String(length=255), nullable=True, comment='Optional remarks or calendar note'),
        sa.PrimaryKeyConstraint('holiday_date', name=op.f('pk_holidays')),
    )
    with op.batch_alter_table('holidays', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_holidays_holiday_date'), ['holiday_date'], unique=False)

    # 2. Table: leave_types
    op.create_table(
        'leave_types',
        sa.Column('leave_type_code', sa.String(length=10), nullable=False, comment='Short code identifying the leave type, e.g. CL, SL, EL'),
        sa.Column('leave_type_name', sa.String(length=100), nullable=False, comment='Descriptive name of the leave type'),
        sa.Column('pay_type', sa.String(length=50), nullable=False, comment='Pay classification, e.g. PAID, UNPAID'),
        sa.Column('annual_quota_days', sa.Numeric(precision=5, scale=1), nullable=False, comment='Standard annual quota in days'),
        sa.Column('prorated_for_joiners', sa.String(length=10), nullable=False, comment="Proration flag for employees joining mid-year ('True'/'False')"),
        sa.Column('carry_forward_allowed', sa.String(length=10), nullable=False, comment='Flag indicating carry forward eligibility to the next financial year'),
        sa.Column('max_carry_forward_days', sa.Integer(), nullable=True, comment='Maximum number of days eligible to roll over'),
        sa.Column('policy_note', sa.Text(), nullable=True, comment='Explanatory guidelines, submission rules, or approval notes'),
        sa.PrimaryKeyConstraint('leave_type_code', name=op.f('pk_leave_types')),
    )
    with op.batch_alter_table('leave_types', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_leave_types_leave_type_code'), ['leave_type_code'], unique=False)

    # 3. Table: attendance
    op.create_table(
        'attendance',
        sa.Column('attendance_id', sa.String(length=20), nullable=False, comment='Unique identifier for attendance log, e.g. ATT-0000001'),
        sa.Column('employee_id', sa.String(length=10), nullable=False, comment='Foreign key referencing employees.employee_id'),
        sa.Column('attendance_date', sa.Date(), nullable=False, comment='Calendar date of attendance'),
        sa.Column('weekday', sa.String(length=20), nullable=False, comment='Day of the week name, e.g. Monday'),
        sa.Column('status', sa.String(length=30), nullable=False, comment='Attendance status: PRESENT, WFH, HALF_DAY_UNPAID, PAID_LEAVE, ABSENT_LOP'),
        sa.Column('leave_type_code', sa.String(length=10), nullable=True, comment='Referenced leave type if status is PAID_LEAVE'),
        sa.Column('check_in', sa.String(length=20), nullable=True, comment='Check-in time (HH:MM)'),
        sa.Column('check_out', sa.String(length=20), nullable=True, comment='Check-out time (HH:MM)'),
        sa.Column('hours_worked', sa.Numeric(precision=5, scale=2), nullable=True, comment='Total calculated hours worked during the day'),
        sa.Column('overtime_hours', sa.Numeric(precision=5, scale=2), nullable=True, comment='Overtime hours worked beyond standard shift'),
        sa.Column('late_flag', sa.String(length=5), nullable=True, comment="Late arrival indicator ('Y'/'N')"),
        sa.Column('source', sa.String(length=50), nullable=True, comment='Source of punch data: Biometric, Web Check-in, HR System'),
        sa.Column('data_quality_flag', sa.String(length=50), nullable=True, comment='Data issue flag, e.g. MISSING_CHECKOUT'),
        sa.Column('department_id', sa.String(length=10), nullable=True, comment='Department of the employee on the date of attendance'),
        sa.ForeignKeyConstraint(['department_id'], ['departments.department_id'], name=op.f('fk_attendance_department_id_departments'), ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['employee_id'], ['employees.employee_id'], name=op.f('fk_attendance_employee_id_employees'), ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['leave_type_code'], ['leave_types.leave_type_code'], name=op.f('fk_attendance_leave_type_code_leave_types'), ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('attendance_id', name=op.f('pk_attendance')),
    )
    with op.batch_alter_table('attendance', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_attendance_attendance_date'), ['attendance_date'], unique=False)
        batch_op.create_index(batch_op.f('ix_attendance_attendance_id'), ['attendance_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_attendance_data_quality_flag'), ['data_quality_flag'], unique=False)
        batch_op.create_index(batch_op.f('ix_attendance_department_id'), ['department_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_attendance_employee_id'), ['employee_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_attendance_leave_type_code'), ['leave_type_code'], unique=False)
        batch_op.create_index(batch_op.f('ix_attendance_status'), ['status'], unique=False)

    # 4. Table: leave_balances
    op.create_table(
        'leave_balances',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False, comment='Surrogate integer primary key'),
        sa.Column('employee_id', sa.String(length=10), nullable=False, comment='Reference to employees.employee_id'),
        sa.Column('as_of_date', sa.Date(), nullable=False, comment='Effective snapshot date for these balances'),
        sa.Column('financial_year', sa.String(length=20), nullable=False, comment='Target financial year identifier, e.g. FY2026-27'),
        sa.Column('cl_entitlement', sa.Numeric(precision=5, scale=1), nullable=False, comment='Casual leave annual allocation'),
        sa.Column('cl_used', sa.Numeric(precision=5, scale=1), nullable=False, comment='Casual leave consumed'),
        sa.Column('cl_balance', sa.Numeric(precision=5, scale=1), nullable=False, comment='Casual leave remaining balance'),
        sa.Column('sl_entitlement', sa.Numeric(precision=5, scale=1), nullable=False, comment='Sick leave annual allocation'),
        sa.Column('sl_used', sa.Numeric(precision=5, scale=1), nullable=False, comment='Sick leave consumed'),
        sa.Column('sl_balance', sa.Numeric(precision=5, scale=1), nullable=False, comment='Sick leave remaining balance'),
        sa.Column('el_used_fy', sa.Numeric(precision=5, scale=1), nullable=False, comment='Earned leave used in this financial year'),
        sa.Column('el_balance', sa.Numeric(precision=5, scale=1), nullable=False, comment='Earned leave available balance'),
        sa.Column('pending_days', sa.Numeric(precision=5, scale=1), nullable=False, comment='Days locked across all pending leave applications'),
        sa.ForeignKeyConstraint(['employee_id'], ['employees.employee_id'], name=op.f('fk_leave_balances_employee_id_employees'), ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_leave_balances')),
    )
    with op.batch_alter_table('leave_balances', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_leave_balances_employee_id'), ['employee_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_leave_balances_financial_year'), ['financial_year'], unique=False)

    # 5. Table: leave_requests
    op.create_table(
        'leave_requests',
        sa.Column('leave_request_id', sa.String(length=20), nullable=False, comment='Unique identifier for leave request, e.g. LR-000137'),
        sa.Column('employee_id', sa.String(length=10), nullable=False, comment='Employee applying for leave'),
        sa.Column('leave_type_code', sa.String(length=10), nullable=False, comment='Requested leave category code'),
        sa.Column('start_date', sa.Date(), nullable=False, comment='Start date of leave (inclusive)'),
        sa.Column('end_date', sa.Date(), nullable=False, comment='End date of leave (inclusive)'),
        sa.Column('days', sa.Numeric(precision=5, scale=1), nullable=False, comment='Total billable leave days requested (excluding weekends & holidays)'),
        sa.Column('reason', sa.String(length=255), nullable=True, comment='Employee-provided reason or justification'),
        sa.Column('status', sa.String(length=20), nullable=False, comment='Request status: PENDING, APPROVED, REJECTED, CANCELLED'),
        sa.Column('applied_on', sa.Date(), nullable=False, comment='Submission date of the request'),
        sa.Column('approver_id', sa.String(length=10), nullable=True, comment='Employee ID of manager or HR approving the request'),
        sa.Column('decided_on', sa.Date(), nullable=True, comment='Date of approval or rejection'),
        sa.ForeignKeyConstraint(['approver_id'], ['employees.employee_id'], name=op.f('fk_leave_requests_approver_id_employees'), ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['employee_id'], ['employees.employee_id'], name=op.f('fk_leave_requests_employee_id_employees'), ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['leave_type_code'], ['leave_types.leave_type_code'], name=op.f('fk_leave_requests_leave_type_code_leave_types'), ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('leave_request_id', name=op.f('pk_leave_requests')),
    )
    with op.batch_alter_table('leave_requests', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_leave_requests_approver_id'), ['approver_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_leave_requests_employee_id'), ['employee_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_leave_requests_end_date'), ['end_date'], unique=False)
        batch_op.create_index(batch_op.f('ix_leave_requests_leave_request_id'), ['leave_request_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_leave_requests_leave_type_code'), ['leave_type_code'], unique=False)
        batch_op.create_index(batch_op.f('ix_leave_requests_start_date'), ['start_date'], unique=False)
        batch_op.create_index(batch_op.f('ix_leave_requests_status'), ['status'], unique=False)


def downgrade() -> None:
    """Downgrade schema: Drop tables in reverse dependency order."""
    # 1. Drop leave_requests
    with op.batch_alter_table('leave_requests', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_leave_requests_status'))
        batch_op.drop_index(batch_op.f('ix_leave_requests_start_date'))
        batch_op.drop_index(batch_op.f('ix_leave_requests_leave_type_code'))
        batch_op.drop_index(batch_op.f('ix_leave_requests_leave_request_id'))
        batch_op.drop_index(batch_op.f('ix_leave_requests_end_date'))
        batch_op.drop_index(batch_op.f('ix_leave_requests_employee_id'))
        batch_op.drop_index(batch_op.f('ix_leave_requests_approver_id'))

    op.drop_table('leave_requests')

    # 2. Drop leave_balances
    with op.batch_alter_table('leave_balances', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_leave_balances_financial_year'))
        batch_op.drop_index(batch_op.f('ix_leave_balances_employee_id'))

    op.drop_table('leave_balances')

    # 3. Drop attendance
    with op.batch_alter_table('attendance', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_attendance_status'))
        batch_op.drop_index(batch_op.f('ix_attendance_leave_type_code'))
        batch_op.drop_index(batch_op.f('ix_attendance_employee_id'))
        batch_op.drop_index(batch_op.f('ix_attendance_department_id'))
        batch_op.drop_index(batch_op.f('ix_attendance_data_quality_flag'))
        batch_op.drop_index(batch_op.f('ix_attendance_attendance_id'))
        batch_op.drop_index(batch_op.f('ix_attendance_attendance_date'))

    op.drop_table('attendance')

    # 4. Drop leave_types
    with op.batch_alter_table('leave_types', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_leave_types_leave_type_code'))

    op.drop_table('leave_types')

    # 5. Drop holidays
    with op.batch_alter_table('holidays', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_holidays_holiday_date'))

    op.drop_table('holidays')
