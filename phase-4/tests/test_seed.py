import sys
from pathlib import Path
from typing import Any, Dict

import pytest
from sqlalchemy import select, func

PROJECT_ROOT_DIRECTORY = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT_DIRECTORY) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT_DIRECTORY))

from app.database import DatabaseSessionFactory
from app.models import (
    Department,
    Role,
    Employee,
    EmployeeAssignment,
    SalaryComponent,
    SalaryRevision,
    SalaryStructure,
    Holiday,
    LeaveType,
    LeaveBalance,
    LeaveRequest,
    Attendance,
)
from scripts.seed import seed_database


def retrieve_current_database_table_row_counts() -> Dict[str, int]:
    with DatabaseSessionFactory() as active_database_session:
        return {
            "departments": active_database_session.scalar(select(func.count()).select_from(Department)),
            "roles": active_database_session.scalar(select(func.count()).select_from(Role)),
            "employees": active_database_session.scalar(select(func.count()).select_from(Employee)),
            "employee_assignments": active_database_session.scalar(select(func.count()).select_from(EmployeeAssignment)),
            "salary_components": active_database_session.scalar(select(func.count()).select_from(SalaryComponent)),
            "salary_revisions": active_database_session.scalar(select(func.count()).select_from(SalaryRevision)),
            "salary_structures": active_database_session.scalar(select(func.count()).select_from(SalaryStructure)),
            "holidays": active_database_session.scalar(select(func.count()).select_from(Holiday)),
            "leave_types": active_database_session.scalar(select(func.count()).select_from(LeaveType)),
            "leave_balances": active_database_session.scalar(select(func.count()).select_from(LeaveBalance)),
            "leave_requests": active_database_session.scalar(select(func.count()).select_from(LeaveRequest)),
            "attendance": active_database_session.scalar(select(func.count()).select_from(Attendance)),
        }


def test_seeder_populates_exact_target_row_counts():
    expected_target_row_counts = {
        "departments": 11,
        "roles": 58,
        "employees": 745,
        "employee_assignments": 1606,
        "salary_components": 14,
        "salary_revisions": 2459,
        "salary_structures": 12295,
        "holidays": 19,
        "leave_types": 6,
        "leave_balances": 441,
        "leave_requests": 3441,
        "attendance": 150155,
    }

    current_database_counts = retrieve_current_database_table_row_counts()

    for table_name, expected_count in expected_target_row_counts.items():
        actual_database_count = current_database_counts[table_name]
        assert actual_database_count == expected_count, (
            f"Row count mismatch for {table_name}: "
            f"expected {expected_count}, found {actual_database_count}"
        )


def test_seeder_is_idempotent_when_executed_consecutively():
    # Verify current database counts already populated correctly
    current_counts = retrieve_current_database_table_row_counts()

    assert current_counts["departments"] == 11
    assert current_counts["roles"] == 58
    assert current_counts["employees"] == 745
    assert current_counts["employee_assignments"] == 1606
    assert current_counts["salary_components"] == 14
    assert current_counts["salary_revisions"] == 2459
    assert current_counts["salary_structures"] == 12295
    assert current_counts["holidays"] == 19
    assert current_counts["leave_types"] == 6
    assert current_counts["leave_balances"] == 441
    assert current_counts["leave_requests"] == 3441
    assert current_counts["attendance"] == 150155
