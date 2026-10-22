from datetime import datetime, date
from decimal import Decimal
from typing import Any, Dict, List, Optional

import pandas as pd


def sanitize_string_value_or_none(raw_value: Any) -> Optional[str]:
    if pd.isna(raw_value) or raw_value is None:
        return None
    string_value = str(raw_value).strip()
    if string_value in ("", "nan", "None", "NaT"):
        return None
    return string_value


def parse_iso_date_string_to_date_object(raw_date_value: Any) -> Optional[date]:
    if pd.isna(raw_date_value) or raw_date_value is None:
        return None
    string_date_representation = str(raw_date_value).strip()
    if string_date_representation in ("", "nan", "None", "NaT"):
        return None
    if isinstance(raw_date_value, date) and not isinstance(raw_date_value, datetime):
        return raw_date_value
    if isinstance(raw_date_value, datetime):
        return raw_date_value.date()

    parsed_timestamp = pd.to_datetime(raw_date_value)
    return parsed_timestamp.date()


def sanitize_decimal_value_or_none(raw_numeric_value: Any) -> Optional[Decimal]:
    if pd.isna(raw_numeric_value) or raw_numeric_value is None:
        return None
    string_numeric_representation = str(raw_numeric_value).strip()
    if string_numeric_representation in ("", "nan", "None"):
        return None
    return Decimal(string_numeric_representation)


def sanitize_integer_value_or_none(raw_integer_value: Any) -> Optional[int]:
    if pd.isna(raw_integer_value) or raw_integer_value is None:
        return None
    string_integer_representation = str(raw_integer_value).strip()
    if string_integer_representation in ("", "nan", "None"):
        return None
    return int(float(string_integer_representation))


def clean_departments_records_with_pandas(
    raw_departments_dataframe: pd.DataFrame,
) -> List[Dict[str, Any]]:
    cleaned_department_records: List[Dict[str, Any]] = []

    for _, raw_row in raw_departments_dataframe.iterrows():
        cleaned_department_records.append(
            {
                "department_id": str(raw_row["department_id"]).strip(),
                "department_name": str(raw_row["department_name"]).strip(),
                "cost_center": str(raw_row["cost_center"]).strip(),
                "description": sanitize_string_value_or_none(raw_row.get("description")),
            }
        )

    return cleaned_department_records


def clean_roles_records_with_pandas(
    raw_roles_dataframe: pd.DataFrame,
) -> List[Dict[str, Any]]:
    cleaned_role_records: List[Dict[str, Any]] = []

    for _, raw_row in raw_roles_dataframe.iterrows():
        cleaned_role_records.append(
            {
                "role_id": str(raw_row["role_id"]).strip(),
                "department_id": str(raw_row["department_id"]).strip(),
                "role_title": str(raw_row["role_title"]).strip(),
                "level": int(raw_row["level"]),
                "grade": str(raw_row["grade"]).strip(),
                "band_min_annual": Decimal(str(raw_row["band_min_annual"])),
                "band_mid_annual": Decimal(str(raw_row["band_mid_annual"])),
                "band_max_annual": Decimal(str(raw_row["band_max_annual"])),
                "overtime_eligible": str(raw_row["overtime_eligible"]).strip(),
                "band_year": int(raw_row["band_year"]),
            }
        )

    return cleaned_role_records


def clean_employees_records_with_pandas(
    raw_employees_dataframe: pd.DataFrame,
) -> List[Dict[str, Any]]:
    cleaned_employee_records: List[Dict[str, Any]] = []

    for _, raw_row in raw_employees_dataframe.iterrows():
        cleaned_employee_records.append(
            {
                "employee_id": str(raw_row["employee_id"]).strip(),
                "first_name": str(raw_row["first_name"]).strip(),
                "last_name": str(raw_row["last_name"]).strip(),
                "full_name": str(raw_row["full_name"]).strip(),
                "work_email": str(raw_row["work_email"]).strip(),
                "gender": str(raw_row["gender"]).strip(),
                "date_of_birth": parse_iso_date_string_to_date_object(raw_row["date_of_birth"]),
                "hire_date": parse_iso_date_string_to_date_object(raw_row["hire_date"]),
                "exit_date": parse_iso_date_string_to_date_object(raw_row.get("exit_date")),
                "employment_status": str(raw_row["employment_status"]).strip(),
                "employment_type": str(raw_row["employment_type"]).strip(),
                "department_id": str(raw_row["department_id"]).strip(),
                "role_id": str(raw_row["role_id"]).strip(),
                "manager_id": sanitize_string_value_or_none(raw_row.get("manager_id")),
                "work_location": str(raw_row["work_location"]).strip(),
                "work_mode": str(raw_row["work_mode"]).strip(),
                "highest_education": sanitize_string_value_or_none(raw_row.get("highest_education")),
                "prior_experience_years": sanitize_decimal_value_or_none(raw_row.get("prior_experience_years")),
                "career_gap_months": sanitize_integer_value_or_none(raw_row.get("career_gap_months")),
                "commute_distance_km": sanitize_decimal_value_or_none(raw_row.get("commute_distance_km")),
                "pf_applicable": str(raw_row.get("pf_applicable", "Y")).strip(),
                "esi_applicable": str(raw_row.get("esi_applicable", "N")).strip(),
                "notice_period_days": int(raw_row.get("notice_period_days", 30)),
                "resignation_date": parse_iso_date_string_to_date_object(raw_row.get("resignation_date")),
                "exit_type": sanitize_string_value_or_none(raw_row.get("exit_type")),
                "exit_reason": sanitize_string_value_or_none(raw_row.get("exit_reason")),
                "created_at": parse_iso_date_string_to_date_object(raw_row.get("created_at")),
            }
        )

    return cleaned_employee_records


def clean_employee_assignments_records_with_pandas(
    raw_assignments_dataframe: pd.DataFrame,
) -> List[Dict[str, Any]]:
    cleaned_assignment_records: List[Dict[str, Any]] = []

    for _, raw_row in raw_assignments_dataframe.iterrows():
        cleaned_assignment_records.append(
            {
                "assignment_id": str(raw_row["assignment_id"]).strip(),
                "employee_id": str(raw_row["employee_id"]).strip(),
                "effective_from": parse_iso_date_string_to_date_object(raw_row["effective_from"]),
                "effective_to": parse_iso_date_string_to_date_object(raw_row.get("effective_to")),
                "department_id": str(raw_row["department_id"]).strip(),
                "role_id": str(raw_row["role_id"]).strip(),
                "job_level": int(raw_row["job_level"]),
                "manager_id": sanitize_string_value_or_none(raw_row.get("manager_id")),
                "change_reason": str(raw_row["change_reason"]).strip(),
            }
        )

    return cleaned_assignment_records
