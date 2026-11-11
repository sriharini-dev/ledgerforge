"""
Database Seeding Script for LedgerForge.
Loads all enterprise workforce and compensation data from CSVs into SQLite/PostgreSQL.
Includes Task 5 extensions: SalaryComponent, SalaryRevision, SalaryStructure.
"""

import sys
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

PROJECT_ROOT_DIRECTORY = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT_DIRECTORY) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT_DIRECTORY))

from app.config import settings
from app.database import DatabaseSessionFactory
from app.models import (
    Department,
    Role,
    Employee,
    EmployeeAssignment,
    SalaryComponent,
    SalaryRevision,
    SalaryStructure,
)
from scripts.data_cleaner import (
    clean_departments_records_with_pandas,
    clean_roles_records_with_pandas,
    clean_employees_records_with_pandas,
    clean_employee_assignments_records_with_pandas,
)

# Insertion order respecting foreign key constraints
TABLE_INSERTION_DEPENDENCY_ORDER: List[Any] = [
    Department,
    Role,
    Employee,
    EmployeeAssignment,
    SalaryComponent,
    SalaryRevision,
    SalaryStructure,
]

# Deletion order (Children -> Parents) to avoid foreign key violations
TABLE_CLEANUP_DEPENDENCY_ORDER: List[Any] = [
    SalaryStructure,
    SalaryRevision,
    SalaryComponent,
    EmployeeAssignment,
    Employee,
    Role,
    Department,
]


def resolve_csv_source_directory() -> Path:
    """Finds the primary workforce CSV folder."""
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


def resolve_salary_csv_source_directory() -> Path:
    """Finds the salary CSV directory containing salary_components, revisions, structures."""
    candidate_salary_paths: List[Path] = [
        PROJECT_ROOT_DIRECTORY / "data" / "salary",
        PROJECT_ROOT_DIRECTORY / "03_Data" / "salary",
        PROJECT_ROOT_DIRECTORY.parent / "data" / "salary",
    ]
    for salary_path in candidate_salary_paths:
        resolved = salary_path.resolve()
        if resolved.exists() and (resolved / "salary_components.csv").exists():
            return resolved

    raise FileNotFoundError(
        "Could not locate salary data directory containing salary_components.csv."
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


def parse_optional_date(val: Any) -> Optional[Any]:
    if val is None or pd.isna(val) or str(val).strip() in ("", "nan", "None"):
        return None
    return datetime.strptime(str(val).strip(), "%Y-%m-%d").date()


def parse_optional_decimal(val: Any, default: Optional[Decimal] = None) -> Optional[Decimal]:
    if val is None or pd.isna(val) or str(val).strip() in ("", "nan", "None"):
        return default
    return Decimal(str(val).strip())


def load_salary_components_from_csv(salary_directory_path: Path, database_session: Session) -> int:
    """Loads salary components definitions and converts Y/N flags to booleans."""
    raw_dataframe = pd.read_csv(salary_directory_path / "salary_components.csv")
    raw_dataframe = raw_dataframe.where(pd.notnull(raw_dataframe), None)

    # Convert Y/N to boolean True/False
    yn_to_boolean = lambda val: str(val).strip().upper() == "Y" if (val is not None and not pd.isna(val)) else False
    raw_dataframe["taxable"] = raw_dataframe["taxable"].apply(yn_to_boolean)
    raw_dataframe["is_fixed"] = raw_dataframe["is_fixed"].apply(yn_to_boolean)

    records = raw_dataframe.to_dict(orient="records")
    component_instances = [SalaryComponent(**record) for record in records]
    database_session.add_all(component_instances)
    return len(component_instances)


def load_salary_revisions_from_csv(salary_directory_path: Path, database_session: Session) -> int:
    """Loads salary revision records, converts decimals and ISO dates."""
    raw_dataframe = pd.read_csv(salary_directory_path / "salary_revisions.csv")

    raw_dataframe["effective_from"] = raw_dataframe["effective_from"].apply(parse_optional_date)
    raw_dataframe["created_at"] = raw_dataframe["created_at"].apply(parse_optional_date)

    raw_dataframe["previous_annual_fixed"] = raw_dataframe["previous_annual_fixed"].apply(parse_optional_decimal)
    raw_dataframe["new_annual_fixed"] = raw_dataframe["new_annual_fixed"].apply(
        lambda val: parse_optional_decimal(val, default=Decimal("0.00"))
    )
    raw_dataframe["pct_change"] = raw_dataframe["pct_change"].apply(parse_optional_decimal)
    raw_dataframe["approved_by"] = raw_dataframe["approved_by"].apply(
        lambda val: None if pd.isna(val) or str(val).strip() in ("", "nan") else str(val).strip()
    )
    raw_dataframe["role_id_after"] = raw_dataframe["role_id_after"].apply(
        lambda val: None if pd.isna(val) or str(val).strip() in ("", "nan") else str(val).strip()
    )

    records = raw_dataframe.to_dict(orient="records")
    revision_instances = [SalaryRevision(**record) for record in records]
    database_session.add_all(revision_instances)
    return len(revision_instances)


def load_salary_structures_from_csv(salary_directory_path: Path, database_session: Session) -> int:
    """Loads salary structures, converts monthly amounts to Decimal and dates."""
    raw_dataframe = pd.read_csv(salary_directory_path / "salary_structures.csv")

    raw_dataframe["effective_from"] = raw_dataframe["effective_from"].apply(parse_optional_date)
    raw_dataframe["effective_to"] = raw_dataframe["effective_to"].apply(parse_optional_date)

    raw_dataframe["monthly_amount"] = raw_dataframe["monthly_amount"].apply(
        lambda val: parse_optional_decimal(val, default=Decimal("0.00"))
    )

    records = raw_dataframe.to_dict(orient="records")
    structure_instances = [SalaryStructure(**record) for record in records]
    database_session.add_all(structure_instances)
    return len(structure_instances)


def execute_atomic_all_or_nothing_seeding_transaction(
    active_database_session: Session,
    csv_source_directory_path: Path,
    salary_csv_directory_path: Path,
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

        inserted_components_count: int = load_salary_components_from_csv(
            salary_csv_directory_path, active_database_session
        )
        print(f"   [+] Loaded {inserted_components_count} salary components")

        inserted_revisions_count: int = load_salary_revisions_from_csv(
            salary_csv_directory_path, active_database_session
        )
        print(f"   [+] Loaded {inserted_revisions_count} salary revisions")

        inserted_structures_count: int = load_salary_structures_from_csv(
            salary_csv_directory_path, active_database_session
        )
        print(f"   [+] Loaded {inserted_structures_count} salary structures")

        print("\n[TRANSACTION] Committing atomic transaction to persistent database...")
        active_database_session.commit()
        print("[TRANSACTION] Atomic transaction successfully committed. All tables populated safely.")

        return {
            "departments": inserted_departments_count,
            "roles": inserted_roles_count,
            "employees": inserted_employees_count,
            "employee_assignments": inserted_assignments_count,
            "salary_components": inserted_components_count,
            "salary_revisions": inserted_revisions_count,
            "salary_structures": inserted_structures_count,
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
    salary_csv_directory_path: Path = resolve_salary_csv_source_directory()

    print("=" * 65)
    print("[SEED] LedgerForge - Company & Salary Data Seeder (Task 3 & 5)")
    print("=" * 65)
    print(f"Workforce CSV Directory: {csv_source_directory_path}")
    print(f"Salary CSV Directory:    {salary_csv_directory_path}\n")

    expected_csv_row_counts: Dict[str, int] = {
        "departments": len(pd.read_csv(csv_source_directory_path / "departments.csv")),
        "roles": len(pd.read_csv(csv_source_directory_path / "roles.csv")),
        "employees": len(pd.read_csv(csv_source_directory_path / "employees.csv")),
        "employee_assignments": len(pd.read_csv(csv_source_directory_path / "employee_assignments.csv")),
        "salary_components": len(pd.read_csv(salary_csv_directory_path / "salary_components.csv")),
        "salary_revisions": len(pd.read_csv(salary_csv_directory_path / "salary_revisions.csv")),
        "salary_structures": len(pd.read_csv(salary_csv_directory_path / "salary_structures.csv")),
    }

    with DatabaseSessionFactory() as active_database_session:
        execute_atomic_all_or_nothing_seeding_transaction(
            active_database_session=active_database_session,
            csv_source_directory_path=csv_source_directory_path,
            salary_csv_directory_path=salary_csv_directory_path,
        )

    with DatabaseSessionFactory() as active_database_session:
        actual_database_row_counts: Dict[str, int] = {
            "departments": active_database_session.scalar(select(func.count()).select_from(Department)),
            "roles": active_database_session.scalar(select(func.count()).select_from(Role)),
            "employees": active_database_session.scalar(select(func.count()).select_from(Employee)),
            "employee_assignments": active_database_session.scalar(select(func.count()).select_from(EmployeeAssignment)),
            "salary_components": active_database_session.scalar(select(func.count()).select_from(SalaryComponent)),
            "salary_revisions": active_database_session.scalar(select(func.count()).select_from(SalaryRevision)),
            "salary_structures": active_database_session.scalar(select(func.count()).select_from(SalaryStructure)),
        }

    print("\n" + "=" * 65)
    print("SEED VERIFICATION TABLE: CSV vs DATABASE")
    print("=" * 65)
    print(f"{'Table Name':<25} | {'CSV Count':<10} | {'DB Count':<10} | {'Status'}")
    print("-" * 65)

    all_table_counts_matched: bool = True
    verification_summary_results: Dict[str, Dict[str, Any]] = {}
    for table_name in expected_csv_row_counts:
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
