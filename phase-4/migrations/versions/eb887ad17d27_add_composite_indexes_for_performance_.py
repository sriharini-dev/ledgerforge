from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = 'eb887ad17d27'
down_revision: Union[str, Sequence[str], None] = 'd5e8f91a2b3c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    attendance_indexes = [idx["name"] for idx in inspector.get_indexes("attendance")]
    if "ix_attendance_emp_date" not in attendance_indexes:
        op.create_index("ix_attendance_emp_date", "attendance", ["employee_id", "attendance_date"])

    salary_indexes = [idx["name"] for idx in inspector.get_indexes("salary_structures")]
    if "ix_salary_structures_emp_eff" not in salary_indexes:
        op.create_index("ix_salary_structures_emp_eff", "salary_structures", ["employee_id", "effective_from"])

    invoice_indexes = [idx["name"] for idx in inspector.get_indexes("invoices")]
    if "ix_invoices_status_due" not in invoice_indexes:
        op.create_index("ix_invoices_status_due", "invoices", ["status", "due_date"])

def downgrade() -> None:
    op.drop_index("ix_invoices_status_due", table_name="invoices")
    op.drop_index("ix_salary_structures_emp_eff", table_name="salary_structures")
    op.drop_index("ix_attendance_emp_date", table_name="attendance")
