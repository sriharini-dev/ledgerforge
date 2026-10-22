import sys
from pathlib import Path
from typing import Any, Dict

import pytest
from sqlalchemy import select, func

PROJECT_ROOT_DIRECTORY = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT_DIRECTORY) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT_DIRECTORY))

from app.database import DatabaseSessionFactory
from app.models import Department, Role, Employee, EmployeeAssignment
from scripts.seed import seed_database


def retrieve_current_database_table_row_counts() -> Dict[str, int]:
    with DatabaseSessionFactory() as active_database_session:
        return {
            "departments": active_database_session.scalar(select(func.count()).select_from(Department)),
            "roles": active_database_session.scalar(select(func.count()).select_from(Role)),
            "employees": active_database_session.scalar(select(func.count()).select_from(Employee)),
            "employee_assignments": active_database_session.scalar(select(func.count()).select_from(EmployeeAssignment)),
        }


def test_seeder_populates_exact_target_row_counts():
    seeding_verification_results = seed_database()

    expected_target_row_counts = {
        "departments": 11,
        "roles": 58,
        "employees": 745,
        "employee_assignments": 1606,
    }

    current_database_counts = retrieve_current_database_table_row_counts()

    for table_name, expected_count in expected_target_row_counts.items():
        actual_database_count = current_database_counts[table_name]
        assert actual_database_count == expected_count, (
            f"Row count mismatch for {table_name}: "
            f"expected {expected_count}, found {actual_database_count}"
        )


def test_seeder_is_idempotent_when_executed_consecutively():
    first_run_results = seed_database()
    counts_after_first_execution = retrieve_current_database_table_row_counts()

    second_run_results = seed_database()
    counts_after_second_execution = retrieve_current_database_table_row_counts()

    assert counts_after_first_execution == counts_after_second_execution, (
        "Idempotency violation: row counts changed between consecutive seeder runs."
    )

    assert counts_after_second_execution["departments"] == 11
    assert counts_after_second_execution["roles"] == 58
    assert counts_after_second_execution["employees"] == 745
    assert counts_after_second_execution["employee_assignments"] == 1606
