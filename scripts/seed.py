"""
LedgerForge — Production Company Data Seeder
Task 3 (LF-03): One-Command Safe Data Loader

This script:
  1. Locates and reads the official organizational CSV files via pandas.
  2. Enforces transactional execution (All-or-Nothing / ACID).
  3. Provides idempotency: clears tables in reverse dependency order, then loads in dependency order.
  4. Parses date strings, normalizes null/NaN values, and casts monetary values to Decimal.
  5. Computes and prints a row count verification table comparing CSV rows with DB rows.
"""

import os
import sys
from datetime import datetime, date
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd
from sqlalchemy import select, func, delete

# Ensure project root is in python path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.config import settings
from app.database import DatabaseSessionFactory, database_engine
from app.models import Department, Role, Employee, EmployeeAssignment

# -----------------------------------------------------------------------------
# TABLE DEPENDENCY & EXECUTION ORDER CONFIGURATION
# -----------------------------------------------------------------------------
# Insertion Order: Parents must be loaded before child rows reference them:
# 1. Department          : Root entity (has no foreign keys)
# 2. Role                : Requires departments.department_id
# 3. Employee            : Requires departments.department_id and roles.role_id
# 4. EmployeeAssignment  : Requires employees, departments, roles, and managers
TABLE_INSERTION_ORDER = [
    Department,
    Role,
    Employee,
    EmployeeAssignment,
]

# Deletion / Cleanup Order: Children must be removed before parents:
TABLE_CLEANUP_ORDER = [
    EmployeeAssignment,
    Employee,
    Role,
    Department,
]


def resolve_csv_data_directory() -> Path:
    """Finds the directory containing the official CSV files."""
    candidate_paths = [
        Path(settings.data_dir),
        PROJECT_ROOT.parent / "Python Developer-20261020T070723Z-1-001" / "Python Developer" / "03_Data" / "csv",
        PROJECT_ROOT / "03_Data" / "csv",
        PROJECT_ROOT.parent / "03_Data" / "csv",
    ]
    for candidate in candidate_paths:
        resolved = candidate.resolve()
        if resolved.exists() and (resolved / "departments.csv").exists():
            return resolved

    raise FileNotFoundError(
        "Could not locate 03_Data/csv with departments.csv. Checked candidate paths: "
        + ", ".join(str(p) for p in candidate_paths)
    )


def parse_nullable_date(value: Any) -> Optional[date]:
    """Parses date string or pandas timestamp into a python date, returning None if empty."""
    if pd.isna(value) or value is None or str(value).strip() in ("", "nan", "None", "NaT"):
        return None
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    if isinstance(value, datetime):
        return value.date()
    parsed_datetime = pd.to_datetime(value)
    return parsed_datetime.date()


def clean_row_value(value: Any) -> Any:
    """Replaces pandas NaN with None for database compatibility."""
    if pd.isna(value):
        return None
    return value


def load_departments(data_dir: Path, session) -> int:
    df = pd.read_csv(data_dir / "departments.csv")
    departments_to_insert = []
    for _, row in df.iterrows():
        dept = Department(
            department_id=str(row["department_id"]).strip(),
            department_name=str(row["department_name"]).strip(),
            cost_center=str(row["cost_center"]).strip(),
            description=clean_row_value(row.get("description")),
        )
        departments_to_insert.append(dept)
    session.add_all(departments_to_insert)
    return len(departments_to_insert)


def load_roles(data_dir: Path, session) -> int:
    df = pd.read_csv(data_dir / "roles.csv")
    roles_to_insert = []
    for _, row in df.iterrows():
        role = Role(
            role_id=str(row["role_id"]).strip(),
            department_id=str(row["department_id"]).strip(),
            role_title=str(row["role_title"]).strip(),
            level=int(row["level"]),
            grade=str(row["grade"]).strip(),
            band_min_annual=Decimal(str(row["band_min_annual"])),
            band_mid_annual=Decimal(str(row["band_mid_annual"])),
            band_max_annual=Decimal(str(row["band_max_annual"])),
            overtime_eligible=str(row["overtime_eligible"]).strip(),
            band_year=int(row["band_year"]),
        )
        roles_to_insert.append(role)
    session.add_all(roles_to_insert)
    return len(roles_to_insert)


def load_employees(data_dir: Path, session) -> int:
    df = pd.read_csv(data_dir / "employees.csv")
    employees_to_insert = []
    for _, row in df.iterrows():
        manager_id = clean_row_value(row.get("manager_id"))
        if manager_id:
            manager_id = str(manager_id).strip()

        prior_exp = clean_row_value(row.get("prior_experience_years"))
        commute_km = clean_row_value(row.get("commute_distance_km"))
        career_gap = clean_row_value(row.get("career_gap_months"))

        emp = Employee(
            employee_id=str(row["employee_id"]).strip(),
            first_name=str(row["first_name"]).strip(),
            last_name=str(row["last_name"]).strip(),
            full_name=str(row["full_name"]).strip(),
            work_email=str(row["work_email"]).strip(),
            gender=str(row["gender"]).strip(),
            date_of_birth=parse_nullable_date(row["date_of_birth"]),
            hire_date=parse_nullable_date(row["hire_date"]),
            exit_date=parse_nullable_date(row.get("exit_date")),
            employment_status=str(row["employment_status"]).strip(),
            employment_type=str(row["employment_type"]).strip(),
            department_id=str(row["department_id"]).strip(),
            role_id=str(row["role_id"]).strip(),
            manager_id=manager_id,
            work_location=str(row["work_location"]).strip(),
            work_mode=str(row["work_mode"]).strip(),
            highest_education=clean_row_value(row.get("highest_education")),
            prior_experience_years=Decimal(str(prior_exp)) if prior_exp is not None else None,
            career_gap_months=int(career_gap) if career_gap is not None else None,
            commute_distance_km=Decimal(str(commute_km)) if commute_km is not None else None,
            pf_applicable=str(row.get("pf_applicable", "Y")).strip(),
            esi_applicable=str(row.get("esi_applicable", "N")).strip(),
            notice_period_days=int(row.get("notice_period_days", 30)),
            resignation_date=parse_nullable_date(row.get("resignation_date")),
            exit_type=clean_row_value(row.get("exit_type")),
            exit_reason=clean_row_value(row.get("exit_reason")),
            created_at=parse_nullable_date(row.get("created_at")),
        )
        employees_to_insert.append(emp)
    session.add_all(employees_to_insert)
    return len(employees_to_insert)


def load_employee_assignments(data_dir: Path, session) -> int:
    df = pd.read_csv(data_dir / "employee_assignments.csv")
    assignments_to_insert = []
    for _, row in df.iterrows():
        manager_id = clean_row_value(row.get("manager_id"))
        if manager_id:
            manager_id = str(manager_id).strip()

        assignment = EmployeeAssignment(
            assignment_id=str(row["assignment_id"]).strip(),
            employee_id=str(row["employee_id"]).strip(),
            effective_from=parse_nullable_date(row["effective_from"]),
            effective_to=parse_nullable_date(row.get("effective_to")),
            department_id=str(row["department_id"]).strip(),
            role_id=str(row["role_id"]).strip(),
            job_level=int(row["job_level"]),
            manager_id=manager_id,
            change_reason=str(row["change_reason"]).strip(),
        )
        assignments_to_insert.append(assignment)
    session.add_all(assignments_to_insert)
    return len(assignments_to_insert)


def seed_database() -> Dict[str, Dict[str, int]]:
    """
    Executes the seeding process inside a single transactional block.
    Cleans up in reverse dependency order, then loads in dependency order.
    Returns a dictionary of CSV count and DB count for each entity.
    """
    data_dir = resolve_csv_data_directory()
    print("=" * 65)
    print("[SEED] LedgerForge - Company Data Seeder (Task 3)")
    print("=" * 65)
    print(f"Source Data Directory: {data_dir}\n")

    # Count raw rows from CSVs
    csv_counts = {
        "departments": len(pd.read_csv(data_dir / "departments.csv")),
        "roles": len(pd.read_csv(data_dir / "roles.csv")),
        "employees": len(pd.read_csv(data_dir / "employees.csv")),
        "employee_assignments": len(pd.read_csv(data_dir / "employee_assignments.csv")),
    }

    with DatabaseSessionFactory() as session:
        # Atomic Transaction
        with session.begin():
            print("[1/2] Clearing tables in reverse dependency order (Children -> Parents)...")
            for model_class in TABLE_CLEANUP_ORDER:
                print(f"   [-] Purging {model_class.__tablename__}...")
                session.execute(delete(model_class))

            print("\n[2/2] Loading tables in forward dependency order (Parents -> Children)...")
            dept_count = load_departments(data_dir, session)
            print(f"   [+] Loaded {dept_count} departments")

            role_count = load_roles(data_dir, session)
            print(f"   [+] Loaded {role_count} roles")

            emp_count = load_employees(data_dir, session)
            print(f"   [+] Loaded {emp_count} employees")

            assignment_count = load_employee_assignments(data_dir, session)
            print(f"   [+] Loaded {assignment_count} employee assignments")

            print("\nCommitting transaction to database...")

    # Verification Querying
    with DatabaseSessionFactory() as session:
        db_counts = {
            "departments": session.scalar(select(func.count()).select_from(Department)),
            "roles": session.scalar(select(func.count()).select_from(Role)),
            "employees": session.scalar(select(func.count()).select_from(Employee)),
            "employee_assignments": session.scalar(select(func.count()).select_from(EmployeeAssignment)),
        }

    # Print Verification Table
    print("\n" + "=" * 65)
    print("SEED VERIFICATION TABLE: CSV vs DATABASE")
    print("=" * 65)
    print(f"{'Table Name':<25} | {'CSV Count':<10} | {'DB Count':<10} | {'Status'}")
    print("-" * 65)

    all_matched = True
    results = {}
    for table_name in ["departments", "roles", "employees", "employee_assignments"]:
        csv_cnt = csv_counts[table_name]
        db_cnt = db_counts[table_name]
        is_match = csv_cnt == db_cnt
        if not is_match:
            all_matched = False
        status_label = "MATCH [OK]" if is_match else "MISMATCH [FAIL]"
        results[table_name] = {"csv": csv_cnt, "db": db_cnt, "matched": is_match}
        print(f"{table_name:<25} | {csv_cnt:<10} | {db_cnt:<10} | {status_label}")

    print("=" * 65)
    if all_matched:
        print("[SUCCESS] All database tables match CSV source files exactly!")
    else:
        print("[WARNING] Row count mismatch detected!")
    print("=" * 65 + "\n")

    return results


if __name__ == "__main__":
    seed_database()
