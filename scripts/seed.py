import sys
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd
from sqlalchemy import select, func, delete
from sqlalchemy.orm import Session

PROJECT_ROOT_DIRECTORY = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT_DIRECTORY) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT_DIRECTORY))

from app.config import settings
from app.database import DatabaseSessionFactory
from app.models import Department, Role, Employee, EmployeeAssignment
from scripts.data_cleaner import (
    clean_departments_records_with_pandas,
    clean_roles_records_with_pandas,
    clean_employees_records_with_pandas,
    clean_employee_assignments_records_with_pandas,
)

TABLE_INSERTION_DEPENDENCY_ORDER: List[Any] = [
    Department,
    Role,
    Employee,
    EmployeeAssignment,
]

TABLE_CLEANUP_DEPENDENCY_ORDER: List[Any] = [
    EmployeeAssignment,
    Employee,
    Role,
    Department,
]


def resolve_csv_source_directory() -> Path:
    candidate_directory_paths: List[Path] = [
        Path(settings.data_dir),
        PROJECT_ROOT_DIRECTORY.parent / "Python Developer-20261020T070723Z-1-001" / "Python Developer" / "03_Data" / "csv",
        PROJECT_ROOT_DIRECTORY / "03_Data" / "csv",
        PROJECT_ROOT_DIRECTORY.parent / "03_Data" / "csv",
    ]
    for directory_path in candidate_directory_paths:
        resolved_directory_path = directory_path.resolve()
        departments_csv_path = resolved_directory_path / "departments.csv"
        if resolved_directory_path.exists() and departments_csv_path.exists():
            return resolved_directory_path

    raise FileNotFoundError(
        "Could not locate directory containing departments.csv. Checked candidate locations: "
        + ", ".join(str(path) for path in candidate_directory_paths)
    )


def load_departments_from_csv(source_directory_path: Path, database_session: Session) -> int:
    raw_dataframe = pd.read_csv(source_directory_path / "departments.csv")
    cleaned_records = clean_departments_records_with_pandas(raw_dataframe)
    department_instances = [Department(**record) for record in cleaned_records]
    database_session.add_all(department_instances)
    return len(department_instances)


def load_roles_from_csv(source_directory_path: Path, database_session: Session) -> int:
    raw_dataframe = pd.read_csv(source_directory_path / "roles.csv")
    cleaned_records = clean_roles_records_with_pandas(raw_dataframe)
    role_instances = [Role(**record) for record in cleaned_records]
    database_session.add_all(role_instances)
    return len(role_instances)


def load_employees_from_csv(source_directory_path: Path, database_session: Session) -> int:
    raw_dataframe = pd.read_csv(source_directory_path / "employees.csv")
    cleaned_records = clean_employees_records_with_pandas(raw_dataframe)
    employee_instances = [Employee(**record) for record in cleaned_records]
    database_session.add_all(employee_instances)
    return len(employee_instances)


def load_employee_assignments_from_csv(source_directory_path: Path, database_session: Session) -> int:
    raw_dataframe = pd.read_csv(source_directory_path / "employee_assignments.csv")
    cleaned_records = clean_employee_assignments_records_with_pandas(raw_dataframe)
    assignment_instances = [EmployeeAssignment(**record) for record in cleaned_records]
    database_session.add_all(assignment_instances)
    return len(assignment_instances)


def execute_atomic_all_or_nothing_seeding_transaction(
    active_database_session: Session,
    csv_source_directory_path: Path,
) -> Dict[str, int]:
    try:
        print("[TRANSACTION] Initializing atomic database transaction (All-or-Nothing / ACID)...")

        print("[1/2] Clearing existing tables in reverse dependency order (Children -> Parents)...")
        for model_class in TABLE_CLEANUP_DEPENDENCY_ORDER:
            print(f"   [-] Purging table: {model_class.__tablename__}...")
            active_database_session.execute(delete(model_class))

        print("\n[2/2] Loading tables in forward dependency order (Parents -> Children)...")
        inserted_departments_count: int = load_departments_from_csv(
            csv_source_directory_path, active_database_session
        )
        print(f"   [+] Loaded {inserted_departments_count} departments")

        inserted_roles_count: int = load_roles_from_csv(
            csv_source_directory_path, active_database_session
        )
        print(f"   [+] Loaded {inserted_roles_count} roles")

        inserted_employees_count: int = load_employees_from_csv(
            csv_source_directory_path, active_database_session
        )
        print(f"   [+] Loaded {inserted_employees_count} employees")

        inserted_assignments_count: int = load_employee_assignments_from_csv(
            csv_source_directory_path, active_database_session
        )
        print(f"   [+] Loaded {inserted_assignments_count} employee assignments")

        print("\n[TRANSACTION] Committing atomic transaction to persistent database...")
        active_database_session.commit()
        print("[TRANSACTION] Atomic transaction successfully committed. All tables populated safely.")

        return {
            "departments": inserted_departments_count,
            "roles": inserted_roles_count,
            "employees": inserted_employees_count,
            "employee_assignments": inserted_assignments_count,
        }

    except Exception as unhandled_seeding_transaction_error:
        print("\n[TRANSACTION ERROR] An unhandled exception occurred during database seeding.")
        print(f"Error Details: {unhandled_seeding_transaction_error}")
        print("[TRANSACTION ROLLBACK] Reverting all uncommitted changes to preserve database integrity...")
        active_database_session.rollback()
        print("[TRANSACTION ROLLBACK] Rollback complete. No corrupt or partially-loaded data was written.")
        raise unhandled_seeding_transaction_error


def seed_database() -> Dict[str, Dict[str, Any]]:
    csv_source_directory_path: Path = resolve_csv_source_directory()
    print("=" * 65)
    print("[SEED] LedgerForge - Company Data Seeder (Task 3)")
    print("=" * 65)
    print(f"Source Data Directory: {csv_source_directory_path}\n")

    expected_csv_row_counts: Dict[str, int] = {
        "departments": len(pd.read_csv(csv_source_directory_path / "departments.csv")),
        "roles": len(pd.read_csv(csv_source_directory_path / "roles.csv")),
        "employees": len(pd.read_csv(csv_source_directory_path / "employees.csv")),
        "employee_assignments": len(pd.read_csv(csv_source_directory_path / "employee_assignments.csv")),
    }

    with DatabaseSessionFactory() as active_database_session:
        execute_atomic_all_or_nothing_seeding_transaction(
            active_database_session=active_database_session,
            csv_source_directory_path=csv_source_directory_path,
        )

    with DatabaseSessionFactory() as active_database_session:
        actual_database_row_counts: Dict[str, int] = {
            "departments": active_database_session.scalar(select(func.count()).select_from(Department)),
            "roles": active_database_session.scalar(select(func.count()).select_from(Role)),
            "employees": active_database_session.scalar(select(func.count()).select_from(Employee)),
            "employee_assignments": active_database_session.scalar(select(func.count()).select_from(EmployeeAssignment)),
        }

    print("\n" + "=" * 65)
    print("SEED VERIFICATION TABLE: CSV vs DATABASE")
    print("=" * 65)
    print(f"{'Table Name':<25} | {'CSV Count':<10} | {'DB Count':<10} | {'Status'}")
    print("-" * 65)

    all_table_counts_matched: bool = True
    verification_summary_results: Dict[str, Dict[str, Any]] = {}
    for table_name in ["departments", "roles", "employees", "employee_assignments"]:
        source_count: int = expected_csv_row_counts[table_name]
        actual_count: int = actual_database_row_counts[table_name]
        is_count_identical: bool = source_count == actual_count
        if not is_count_identical:
            all_table_counts_matched = False
        verification_status_label: str = "MATCH [OK]" if is_count_identical else "MISMATCH [FAIL]"
        verification_summary_results[table_name] = {
            "source_csv_count": source_count,
            "database_count": actual_count,
            "is_matched": is_count_identical,
        }
        print(f"{table_name:<25} | {source_count:<10} | {actual_count:<10} | {verification_status_label}")

    print("=" * 65)
    if all_table_counts_matched:
        print("[SUCCESS] All database tables match CSV source files exactly!")
    else:
        print("[WARNING] Row count mismatch detected!")
    print("=" * 65 + "\n")

    return verification_summary_results


if __name__ == "__main__":
    seed_database()
