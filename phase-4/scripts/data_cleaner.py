from datetime import datetime, date
from decimal import Decimal
from typing import Any, Dict, List, Optional

import pandas as pd


def sanitize_string_value_or_none(raw_field_value: Any) -> Optional[str]:
    if pd.isna(raw_field_value) or raw_field_value is None:
        return None

    cleaned_string_representation: str = str(raw_field_value).strip()
    if cleaned_string_representation in ("", "nan", "None", "NaT"):
        return None

    return cleaned_string_representation


def parse_iso_date_string_to_date_object(raw_date_value: Any) -> Optional[date]:
    if pd.isna(raw_date_value) or raw_date_value is None:
        return None

    cleaned_date_representation: str = str(raw_date_value).strip()
    if cleaned_date_representation in ("", "nan", "None", "NaT"):
        return None

    if isinstance(raw_date_value, date) and not isinstance(raw_date_value, datetime):
        return raw_date_value

    if isinstance(raw_date_value, datetime):
        return raw_date_value.date()

    parsed_timestamp_object = pd.to_datetime(raw_date_value)
    return parsed_timestamp_object.date()


def sanitize_decimal_value_or_none(raw_numeric_value: Any) -> Optional[Decimal]:
    if pd.isna(raw_numeric_value) or raw_numeric_value is None:
        return None

    cleaned_numeric_representation: str = str(raw_numeric_value).strip()
    if cleaned_numeric_representation in ("", "nan", "None"):
        return None

    return Decimal(cleaned_numeric_representation)


def sanitize_integer_value_or_none(raw_integer_value: Any) -> Optional[int]:
    if pd.isna(raw_integer_value) or raw_integer_value is None:
        return None

    cleaned_integer_representation: str = str(raw_integer_value).strip()
    if cleaned_integer_representation in ("", "nan", "None"):
        return None

    return int(float(cleaned_integer_representation))


def clean_departments_records_with_pandas(
    raw_departments_dataframe: pd.DataFrame,
) -> List[Dict[str, Any]]:
    cleaned_department_records_collection: List[Dict[str, Any]] = []

    for dataframe_row_index, raw_department_series in raw_departments_dataframe.iterrows():
        extracted_department_identifier: str = str(raw_department_series["department_id"]).strip()
        extracted_department_title: str = str(raw_department_series["department_name"]).strip()
        extracted_cost_center_code: str = str(raw_department_series["cost_center"]).strip()
        extracted_department_description: Optional[str] = sanitize_string_value_or_none(
            raw_department_series.get("description")
        )

        cleaned_department_record: Dict[str, Any] = {
            "department_id": extracted_department_identifier,
            "department_name": extracted_department_title,
            "cost_center": extracted_cost_center_code,
            "description": extracted_department_description,
        }
        cleaned_department_records_collection.append(cleaned_department_record)

    return cleaned_department_records_collection


def clean_roles_records_with_pandas(
    raw_roles_dataframe: pd.DataFrame,
) -> List[Dict[str, Any]]:
    cleaned_role_records_collection: List[Dict[str, Any]] = []

    for dataframe_row_index, raw_role_series in raw_roles_dataframe.iterrows():
        extracted_role_identifier: str = str(raw_role_series["role_id"]).strip()
        extracted_department_identifier: str = str(raw_role_series["department_id"]).strip()
        extracted_role_title: str = str(raw_role_series["role_title"]).strip()
        extracted_hierarchy_level: int = int(raw_role_series["level"])
        extracted_grade_classification: str = str(raw_role_series["grade"]).strip()
        extracted_minimum_annual_salary: Decimal = Decimal(str(raw_role_series["band_min_annual"]))
        extracted_midpoint_annual_salary: Decimal = Decimal(str(raw_role_series["band_mid_annual"]))
        extracted_maximum_annual_salary: Decimal = Decimal(str(raw_role_series["band_max_annual"]))
        extracted_overtime_eligibility_status: str = str(raw_role_series["overtime_eligible"]).strip()
        extracted_pay_band_reference_year: int = int(raw_role_series["band_year"])

        cleaned_role_record: Dict[str, Any] = {
            "role_id": extracted_role_identifier,
            "department_id": extracted_department_identifier,
            "role_title": extracted_role_title,
            "level": extracted_hierarchy_level,
            "grade": extracted_grade_classification,
            "band_min_annual": extracted_minimum_annual_salary,
            "band_mid_annual": extracted_midpoint_annual_salary,
            "band_max_annual": extracted_maximum_annual_salary,
            "overtime_eligible": extracted_overtime_eligibility_status,
            "band_year": extracted_pay_band_reference_year,
        }
        cleaned_role_records_collection.append(cleaned_role_record)

    return cleaned_role_records_collection


def clean_employees_records_with_pandas(
    raw_employees_dataframe: pd.DataFrame,
) -> List[Dict[str, Any]]:
    cleaned_employee_records_collection: List[Dict[str, Any]] = []

    for dataframe_row_index, raw_employee_series in raw_employees_dataframe.iterrows():
        extracted_employee_identifier: str = str(raw_employee_series["employee_id"]).strip()
        extracted_first_name: str = str(raw_employee_series["first_name"]).strip()
        extracted_last_name: str = str(raw_employee_series["last_name"]).strip()
        extracted_full_name: str = str(raw_employee_series["full_name"]).strip()
        extracted_work_email_address: str = str(raw_employee_series["work_email"]).strip()
        extracted_gender_identity: str = str(raw_employee_series["gender"]).strip()
        extracted_date_of_birth: Optional[date] = parse_iso_date_string_to_date_object(
            raw_employee_series["date_of_birth"]
        )
        extracted_company_hire_date: Optional[date] = parse_iso_date_string_to_date_object(
            raw_employee_series["hire_date"]
        )
        extracted_company_exit_date: Optional[date] = parse_iso_date_string_to_date_object(
            raw_employee_series.get("exit_date")
        )
        extracted_employment_status: str = str(raw_employee_series["employment_status"]).strip()
        extracted_employment_type: str = str(raw_employee_series["employment_type"]).strip()
        extracted_assigned_department_id: str = str(raw_employee_series["department_id"]).strip()
        extracted_assigned_role_id: str = str(raw_employee_series["role_id"]).strip()
        extracted_reporting_manager_id: Optional[str] = sanitize_string_value_or_none(
            raw_employee_series.get("manager_id")
        )
        extracted_primary_work_location: str = str(raw_employee_series["work_location"]).strip()
        extracted_primary_work_mode: str = str(raw_employee_series["work_mode"]).strip()
        extracted_highest_education_level: Optional[str] = sanitize_string_value_or_none(
            raw_employee_series.get("highest_education")
        )
        extracted_prior_experience_years: Optional[Decimal] = sanitize_decimal_value_or_none(
            raw_employee_series.get("prior_experience_years")
        )
        extracted_career_gap_months: Optional[int] = sanitize_integer_value_or_none(
            raw_employee_series.get("career_gap_months")
        )
        extracted_commute_distance_km: Optional[Decimal] = sanitize_decimal_value_or_none(
            raw_employee_series.get("commute_distance_km")
        )
        extracted_provident_fund_applicability: str = str(
            raw_employee_series.get("pf_applicable", "Y")
        ).strip()
        extracted_state_insurance_applicability: str = str(
            raw_employee_series.get("esi_applicable", "N")
        ).strip()
        extracted_notice_period_days_count: int = int(
            raw_employee_series.get("notice_period_days", 30)
        )
        extracted_official_resignation_date: Optional[date] = parse_iso_date_string_to_date_object(
            raw_employee_series.get("resignation_date")
        )
        extracted_formal_exit_type: Optional[str] = sanitize_string_value_or_none(
            raw_employee_series.get("exit_type")
        )
        extracted_formal_exit_reason: Optional[str] = sanitize_string_value_or_none(
            raw_employee_series.get("exit_reason")
        )
        extracted_system_record_creation_date: Optional[date] = parse_iso_date_string_to_date_object(
            raw_employee_series.get("created_at")
        )

        cleaned_employee_record: Dict[str, Any] = {
            "employee_id": extracted_employee_identifier,
            "first_name": extracted_first_name,
            "last_name": extracted_last_name,
            "full_name": extracted_full_name,
            "work_email": extracted_work_email_address,
            "gender": extracted_gender_identity,
            "date_of_birth": extracted_date_of_birth,
            "hire_date": extracted_company_hire_date,
            "exit_date": extracted_company_exit_date,
            "employment_status": extracted_employment_status,
            "employment_type": extracted_employment_type,
            "department_id": extracted_assigned_department_id,
            "role_id": extracted_assigned_role_id,
            "manager_id": extracted_reporting_manager_id,
            "work_location": extracted_primary_work_location,
            "work_mode": extracted_primary_work_mode,
            "highest_education": extracted_highest_education_level,
            "prior_experience_years": extracted_prior_experience_years,
            "career_gap_months": extracted_career_gap_months,
            "commute_distance_km": extracted_commute_distance_km,
            "pf_applicable": extracted_provident_fund_applicability,
            "esi_applicable": extracted_state_insurance_applicability,
            "notice_period_days": extracted_notice_period_days_count,
            "resignation_date": extracted_official_resignation_date,
            "exit_type": extracted_formal_exit_type,
            "exit_reason": extracted_formal_exit_reason,
            "created_at": extracted_system_record_creation_date,
        }
        cleaned_employee_records_collection.append(cleaned_employee_record)

    return cleaned_employee_records_collection


def clean_employee_assignments_records_with_pandas(
    raw_assignments_dataframe: pd.DataFrame,
) -> List[Dict[str, Any]]:
    cleaned_assignment_records_collection: List[Dict[str, Any]] = []

    for dataframe_row_index, raw_assignment_series in raw_assignments_dataframe.iterrows():
        extracted_assignment_identifier: str = str(raw_assignment_series["assignment_id"]).strip()
        extracted_employee_identifier: str = str(raw_assignment_series["employee_id"]).strip()
        extracted_assignment_effective_from_date: Optional[date] = parse_iso_date_string_to_date_object(
            raw_assignment_series["effective_from"]
        )
        extracted_assignment_effective_to_date: Optional[date] = parse_iso_date_string_to_date_object(
            raw_assignment_series.get("effective_to")
        )
        extracted_assigned_department_id: str = str(raw_assignment_series["department_id"]).strip()
        extracted_assigned_role_id: str = str(raw_assignment_series["role_id"]).strip()
        extracted_job_level_ranking: int = int(raw_assignment_series["job_level"])
        extracted_reporting_manager_id: Optional[str] = sanitize_string_value_or_none(
            raw_assignment_series.get("manager_id")
        )
        extracted_assignment_change_reason: str = str(raw_assignment_series["change_reason"]).strip()

        cleaned_assignment_record: Dict[str, Any] = {
            "assignment_id": extracted_assignment_identifier,
            "employee_id": extracted_employee_identifier,
            "effective_from": extracted_assignment_effective_from_date,
            "effective_to": extracted_assignment_effective_to_date,
            "department_id": extracted_assigned_department_id,
            "role_id": extracted_assigned_role_id,
            "job_level": extracted_job_level_ranking,
            "manager_id": extracted_reporting_manager_id,
            "change_reason": extracted_assignment_change_reason,
        }
        cleaned_assignment_records_collection.append(cleaned_assignment_record)

    return cleaned_assignment_records_collection
