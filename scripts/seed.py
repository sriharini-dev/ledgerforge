import os
import sys
from datetime import datetime, date
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd
from sqlalchemy import select, func, delete
from sqlalchemy.orm import Session

PROJECT_ROOT_DIRECTORY = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT_DIRECTORY) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT_DIRECTORY))

from app.config import settings
from app.database import DatabaseSessionFactory, database_engine
from app.models import Department, Role, Employee, EmployeeAssignment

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


def sanitize_nullable_field_value(raw_field_value: Any) -> Any:
    if pd.isna(raw_field_value):
        return None
    return raw_field_value


def parse_date_string_to_date_object(raw_date_value: Any) -> Optional[date]:
    if pd.isna(raw_date_value) or raw_date_value is None:
        return None
    string_representation = str(raw_date_value).strip()
    if string_representation in ("", "nan", "None", "NaT"):
        return None
    if isinstance(raw_date_value, date) and not isinstance(raw_date_value, datetime):
        return raw_date_value
    if isinstance(raw_date_value, datetime):
        return raw_date_value.date()
    parsed_timestamp = pd.to_datetime(raw_date_value)
    return parsed_timestamp.date()


def load_departments_from_csv(source_directory_path: Path, database_session: Session) -> int:
    departments_csv_file_path = source_directory_path / "departments.csv"
    departments_dataframe = pd.read_csv(departments_csv_file_path)

    departments_to_insert: List[Department] = []
    for _, department_row in departments_dataframe.iterrows():
        department_instance = Department(
            department_id=str(department_row["department_id"]).strip(),
            department_name=str(department_row["department_name"]).strip(),
            cost_center=str(department_row["cost_center"]).strip(),
            description=sanitize_nullable_field_value(department_row.get("description")),
        )
        departments_to_insert.append(department_instance)

    database_session.add_all(departments_to_insert)
    return len(departments_to_insert)


def load_roles_from_csv(source_directory_path: Path, database_session: Session) -> int:
    roles_csv_file_path = source_directory_path / "roles.csv"
    roles_dataframe = pd.read_csv(roles_csv_file_path)

    roles_to_insert: List[Role] = []
    for _, role_row in roles_dataframe.iterrows():
        role_instance = Role(
            role_id=str(role_row["role_id"]).strip(),
            department_id=str(role_row["department_id"]).strip(),
            role_title=str(role_row["role_title"]).strip(),
            level=int(role_row["level"]),
            grade=str(role_row["grade"]).strip(),
            band_min_annual=Decimal(str(role_row["band_min_annual"])),
            band_mid_annual=Decimal(str(role_row["band_mid_annual"])),
            band_max_annual=Decimal(str(role_row["band_max_annual"])),
            overtime_eligible=str(role_row["overtime_eligible"]).strip(),
            band_year=int(role_row["band_year"]),
        )
        roles_to_insert.append(role_instance)

    database_session.add_all(roles_to_insert)
    return len(roles_to_insert)


def load_employees_from_csv(source_directory_path: Path, database_session: Session) -> int:
    employees_csv_file_path = source_directory_path / "employees.csv"
    employees_dataframe = pd.read_csv(employees_csv_file_path)

    employees_to_insert: List[Employee] = []
    for _, employee_row in employees_dataframe.iterrows():
        manager_id_raw_value = sanitize_nullable_field_value(employee_row.get("manager_id"))
        sanitized_manager_id = str(manager_id_raw_value).strip() if manager_id_raw_value else None

        prior_experience_raw_value = sanitize_nullable_field_value(employee_row.get("prior_experience_years"))
        commute_distance_raw_value = sanitize_nullable_field_value(employee_row.get("commute_distance_km"))
        career_gap_months_raw_value = sanitize_nullable_field_value(employee_row.get("career_gap_months"))

        employee_instance = Employee(
            employee_id=str(employee_row["employee_id"]).strip(),
            first_name=str(employee_row["first_name"]).strip(),
            last_name=str(employee_row["last_name"]).strip(),
            full_name=str(employee_row["full_name"]).strip(),
            work_email=str(employee_row["work_email"]).strip(),
            gender=str(employee_row["gender"]).strip(),
            date_of_birth=parse_date_string_to_date_object(employee_row["date_of_birth"]),
            hire_date=parse_date_string_to_date_object(employee_row["hire_date"]),
            exit_date=parse_date_string_to_date_object(employee_row.get("exit_date")),
            employment_status=str(employee_row["employment_status"]).strip(),
            employment_type=str(employee_row["employment_type"]).strip(),
            department_id=str(employee_row["department_id"]).strip(),
            role_id=str(employee_row["role_id"]).strip(),
            manager_id=sanitized_manager_id,
            work_location=str(employee_row["work_location"]).strip(),
            work_mode=str(employee_row["work_mode"]).strip(),
            highest_education=sanitize_nullable_field_value(employee_row.get("highest_education")),
            prior_experience_years=Decimal(str(prior_experience_raw_value)) if prior_experience_raw_value is not None else None,
            career_gap_months=int(career_gap_months_raw_value) if career_gap_months_raw_value is not None else None,
            commute_distance_km=Decimal(str(commute_distance_raw_value)) if commute_distance_raw_value is not None else None,
            pf_applicable=str(employee_row.get("pf_applicable", "Y")).strip(),
            esi_applicable=str(employee_row.get("esi_applicable", "N")).strip(),
            notice_period_days=int(employee_row.get("notice_period_days", 30)),
            resignation_date=parse_date_string_to_date_object(employee_row.get("resignation_date")),
            exit_type=sanitize_nullable_field_value(employee_row.get("exit_type")),
            exit_reason=sanitize_nullable_field_value(employee_row.get("exit_reason")),
            created_at=parse_date_string_to_date_object(employee_row.get("created_at")),
        )
        employees_to_insert.append(employee_instance)

    database_session.add_all(employees_to_insert)
    return len(employees_to_insert)


def load_employee_assignments_from_csv(source_directory_path: Path, database_session: Session) -> int:
    assignments_csv_file_path = source_directory_path / "employee_assignments.csv"
    assignments_dataframe = pd.read_csv(assignments_csv_file_path)

    assignments_to_insert: List[EmployeeAssignment] = []
    for _, assignment_row in assignments_dataframe.iterrows():
        manager_id_raw_value = sanitize_nullable_field_value(assignment_row.get("manager_id"))
        sanitized_manager_id = str(manager_id_raw_value).strip() if manager_id_raw_value else None

        assignment_instance = EmployeeAssignment(
            assignment_id=str(assignment_row["assignment_id"]).strip(),
            employee_id=str(assignment_row["employee_id"]).strip(),
            effective_from=parse_date_string_to_date_object(assignment_row["effective_from"]),
            effective_to=parse_date_string_to_date_object(assignment_row.get("effective_to")),
            department_id=str(assignment_row["department_id"]).strip(),
            role_id=str(assignment_row["role_id"]).strip(),
            job_level=int(assignment_row["job_level"]),
            manager_id=sanitized_manager_id,
            change_reason=str(assignment_row["change_reason"]).strip(),
        )
        assignments_to_insert.append(assignment_instance)

    database_session.add_all(assignments_to_insert)
    return len(assignments_to_insert)


def seed_database() -> Dict[str, Dict[str, Any]]:
    csv_source_directory_path = resolve_csv_source_directory()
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
        with active_database_session.begin():
            print("[1/2] Clearing existing tables in reverse dependency order (Children -> Parents)...")
            for model_class in TABLE_CLEANUP_DEPENDENCY_ORDER:
                print(f"   [-] Purging table: {model_class.__tablename__}...")
                active_database_session.execute(delete(model_class))

            print("\n[2/2] Loading tables in forward dependency order (Parents -> Children)...")
            inserted_departments_count = load_departments_from_csv(csv_source_directory_path, active_database_session)
            print(f"   [+] Loaded {inserted_departments_count} departments")

            inserted_roles_count = load_roles_from_csv(csv_source_directory_path, active_database_session)
            print(f"   [+] Loaded {inserted_roles_count} roles")

            inserted_employees_count = load_employees_from_csv(csv_source_directory_path, active_database_session)
            print(f"   [+] Loaded {inserted_employees_count} employees")

            inserted_assignments_count = load_employee_assignments_from_csv(csv_source_directory_path, active_database_session)
            print(f"   [+] Loaded {inserted_assignments_count} employee assignments")

            print("\nCommitting atomic transaction to database...")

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

    all_table_counts_matched = True
    verification_summary_results: Dict[str, Dict[str, Any]] = {}
    for table_name in ["departments", "roles", "employees", "employee_assignments"]:
        source_count = expected_csv_row_counts[table_name]
        actual_count = actual_database_row_counts[table_name]
        is_count_identical = source_count == actual_count
        if not is_count_identical:
            all_table_counts_matched = False
        verification_status_label = "MATCH [OK]" if is_count_identical else "MISMATCH [FAIL]"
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
