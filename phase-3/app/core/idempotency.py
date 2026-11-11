from typing import Any, Optional, List
from sqlalchemy.orm import Session


class DuplicatePostingException(ValueError):
    pass


class IdempotencyGuard:
    @staticmethod
    def ensure_not_posted(
        record: Any,
        ledger_field_name: str,
        resource_type: str,
        resource_id: str,
        custom_error_class: type = DuplicatePostingException
    ) -> None:
        posted_entry_id = getattr(record, ledger_field_name, None)
        if posted_entry_id:
            raise custom_error_class(
                f"Duplicate posting rejected: {resource_type} '{resource_id}' has already been posted "
                f"under ledger entry '{posted_entry_id}'."
            )

    @staticmethod
    def ensure_status_not_posted(
        status_value: str,
        prohibited_statuses: List[str],
        resource_type: str,
        resource_id: str,
        ledger_entry_id: Optional[str] = None,
        custom_error_class: type = DuplicatePostingException
    ) -> None:
        if status_value in prohibited_statuses:
            entry_info = f" under ledger entry '{ledger_entry_id}'" if ledger_entry_id else ""
            raise custom_error_class(
                f"Duplicate posting rejected: {resource_type} for '{resource_id}' is ALREADY posted"
                f"{entry_info} (Status: '{status_value}')."
            )

    @staticmethod
    def ensure_unique_key(
        session: Session,
        model_class: Any,
        key_field_name: str,
        key_value: Optional[str],
        record_id_field: str,
        current_record_id: str,
        custom_error_class: type = DuplicatePostingException
    ) -> None:
        if not key_value:
            return

        column_attr = getattr(model_class, key_field_name)
        existing_record = (
            session.query(model_class)
            .filter(column_attr == key_value)
            .first()
        )
        if existing_record:
            existing_id = getattr(existing_record, record_id_field, "unknown")
            if str(existing_id) != str(current_record_id):
                raise custom_error_class(
                    f"Idempotency violation: Key '{key_value}' was already used for run '{existing_id}'."
                )
