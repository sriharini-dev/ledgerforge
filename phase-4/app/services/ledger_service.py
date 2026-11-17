from decimal import Decimal, ROUND_HALF_UP
from datetime import date
from pathlib import Path
from typing import Dict, List, Any, Optional, Union
import pandas as pd

from app.schemas.ledger_schema import (
    JournalEntryInsertionSchema,
    JournalLineInsertionSchema,
    JournalEntryReadSchema,
    JournalLineReadSchema,
    AccountBalanceQuerySchema,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
CANONICAL_DATA_DIRECTORY = Path(r"D:\growmar\Python Developer-20261020T070723Z-1-001\Python Developer\03_Data\csv")
FALLBACK_DATA_DIRECTORY = PROJECT_ROOT / "data" / "csv"
TWO_DECIMAL_PLACES = Decimal("0.01")


class UnbalancedJournalEntryException(ValueError):
    pass


class ImmutableLedgerModificationException(PermissionError):
    pass


class NonExistentAccountCodeException(KeyError):
    pass


class DoubleEntryLedgerService:
    def __init__(self, data_directory_path: Optional[Path] = None):
        if data_directory_path and data_directory_path.exists():
            self.data_directory_path = data_directory_path
        elif CANONICAL_DATA_DIRECTORY.exists():
            self.data_directory_path = CANONICAL_DATA_DIRECTORY
        else:
            self.data_directory_path = FALLBACK_DATA_DIRECTORY
        self._load_chart_of_accounts_and_ledgers()

    def _load_chart_of_accounts_and_ledgers(self) -> None:
        target_dir = self.data_directory_path
        chart_of_accounts_file = target_dir / "chart_of_accounts.csv"
        journal_entries_file = target_dir / "journal_entries.csv"
        journal_lines_file = target_dir / "journal_lines.csv"

        if chart_of_accounts_file.exists() and journal_entries_file.exists() and journal_lines_file.exists():
            self.chart_of_accounts_dataframe = pd.read_csv(chart_of_accounts_file)
            self.journal_entries_dataframe = pd.read_csv(journal_entries_file)
            self.journal_lines_dataframe = pd.read_csv(journal_lines_file)
            self.chart_of_accounts_lookup: Dict[int, Dict[str, Any]] = self.chart_of_accounts_dataframe.set_index("account_code").to_dict(orient="index")
        else:
            self.chart_of_accounts_dataframe = pd.DataFrame()
            self.journal_entries_dataframe = pd.DataFrame()
            self.journal_lines_dataframe = pd.DataFrame()
            self.chart_of_accounts_lookup = {}

    @staticmethod
    def _quantize_monetary_decimal(monetary_amount: Union[Decimal, float, int, str]) -> Decimal:
        if monetary_amount is None:
            return Decimal("0.00")
        if not isinstance(monetary_amount, Decimal):
            monetary_amount = Decimal(str(monetary_amount))
        return monetary_amount.quantize(TWO_DECIMAL_PLACES, rounding=ROUND_HALF_UP)

    @staticmethod
    def _derive_financial_year_identifier(calendar_date: date) -> str:
        calendar_year = calendar_date.year
        calendar_month = calendar_date.month
        if calendar_month >= 4:
            start_year = calendar_year
            end_year_short = str(calendar_year + 1)[-2:]
        else:
            start_year = calendar_year - 1
            end_year_short = str(calendar_year)[-2:]
        return f"{start_year}-{end_year_short}"

    @staticmethod
    def _derive_posting_period_identifier(calendar_date: date) -> str:
        return f"{calendar_date.year:04d}-{calendar_date.month:02d}"

    def _generate_sequential_journal_entry_identifier(self) -> str:
        existing_identifiers = self.journal_entries_dataframe["entry_id"].dropna().tolist()
        numeric_indices = [
            int(identifier.replace("JE-", ""))
            for identifier in existing_identifiers
            if str(identifier).startswith("JE-")
        ]
        maximum_index = max(numeric_indices) if numeric_indices else 0
        return f"JE-{maximum_index + 1:06d}"

    def _generate_sequential_journal_line_identifier(self) -> str:
        existing_line_identifiers = self.journal_lines_dataframe["line_id"].dropna().tolist()
        numeric_line_indices = [
            int(identifier.replace("JL-", ""))
            for identifier in existing_line_identifiers
            if str(identifier).startswith("JL-")
        ]
        maximum_line_index = max(numeric_line_indices) if numeric_line_indices else 0
        return f"JL-{maximum_line_index + 1:06d}"

    def create_journal_entry(
        self,
        journal_entry_payload: JournalEntryInsertionSchema
    ) -> JournalEntryReadSchema:
        accumulated_debit_sum = Decimal("0.00")
        accumulated_credit_sum = Decimal("0.00")

        if not journal_entry_payload.journal_lines:
            raise UnbalancedJournalEntryException("Journal entry must contain at least one debit and one credit line.")

        for line_item in journal_entry_payload.journal_lines:
            if line_item.account_code not in self.chart_of_accounts_lookup:
                raise NonExistentAccountCodeException(
                    f"Account code {line_item.account_code} does not exist in chart of accounts."
                )

            quantized_debit = self._quantize_monetary_decimal(line_item.debit_amount)
            quantized_credit = self._quantize_monetary_decimal(line_item.credit_amount)

            accumulated_debit_sum += quantized_debit
            accumulated_credit_sum += quantized_credit

        imbalance_difference = abs(accumulated_debit_sum - accumulated_credit_sum)
        if imbalance_difference != Decimal("0.00"):
            raise UnbalancedJournalEntryException(
                f"Unbalanced journal entry refused. Total Debits: {accumulated_debit_sum}, "
                f"Total Credits: {accumulated_credit_sum}. Imbalance difference: {imbalance_difference}."
            )

        new_entry_identifier = self._generate_sequential_journal_entry_identifier()
        financial_year_code = self._derive_financial_year_identifier(journal_entry_payload.entry_date)
        posting_period_code = self._derive_posting_period_identifier(journal_entry_payload.entry_date)
        current_timestamp_string = f"{journal_entry_payload.entry_date} 12:00:00"

        created_entry_dictionary = {
            "entry_id": new_entry_identifier,
            "entry_date": str(journal_entry_payload.entry_date),
            "posting_period": posting_period_code,
            "financial_year": financial_year_code,
            "description": journal_entry_payload.description,
            "source_type": journal_entry_payload.source_type,
            "source_id": journal_entry_payload.source_id,
            "status": "POSTED",
            "total_debit": float(accumulated_debit_sum),
            "total_credit": float(accumulated_credit_sum),
            "reversal_of_source_id": None,
            "created_by": journal_entry_payload.created_by,
            "created_at": current_timestamp_string,
        }

        created_journal_line_objects: List[JournalLineReadSchema] = []
        new_line_records_list: List[Dict[str, Any]] = []

        for sequential_line_index, raw_line_item in enumerate(journal_entry_payload.journal_lines, start=1):
            generated_line_identifier = self._generate_sequential_journal_line_identifier()
            debit_decimal = self._quantize_monetary_decimal(raw_line_item.debit_amount)
            credit_decimal = self._quantize_monetary_decimal(raw_line_item.credit_amount)

            line_dictionary = {
                "line_id": generated_line_identifier,
                "entry_id": new_entry_identifier,
                "line_no": sequential_line_index,
                "account_code": raw_line_item.account_code,
                "debit": float(debit_decimal),
                "credit": float(credit_decimal),
                "cost_center_department_id": raw_line_item.cost_center_department_id,
                "line_description": raw_line_item.line_description or journal_entry_payload.description,
            }

            new_line_records_list.append(line_dictionary)
            created_journal_line_objects.append(
                JournalLineReadSchema(
                    line_id=generated_line_identifier,
                    entry_id=new_entry_identifier,
                    line_number=sequential_line_index,
                    account_code=raw_line_item.account_code,
                    debit_amount=debit_decimal,
                    credit_amount=credit_decimal,
                    line_description=raw_line_item.line_description or journal_entry_payload.description,
                    cost_center_department_id=raw_line_item.cost_center_department_id,
                )
            )

        self.journal_entries_dataframe = pd.concat(
            [self.journal_entries_dataframe, pd.DataFrame([created_entry_dictionary])],
            ignore_index=True
        )
        self.journal_lines_dataframe = pd.concat(
            [self.journal_lines_dataframe, pd.DataFrame(new_line_records_list)],
            ignore_index=True
        )

        return JournalEntryReadSchema(
            entry_id=new_entry_identifier,
            entry_date=journal_entry_payload.entry_date,
            posting_period=posting_period_code,
            financial_year=financial_year_code,
            description=journal_entry_payload.description,
            source_type=journal_entry_payload.source_type,
            source_id=journal_entry_payload.source_id,
            status="POSTED",
            total_debit_amount=accumulated_debit_sum,
            total_credit_amount=accumulated_credit_sum,
            reversal_of_source_id=None,
            created_by=journal_entry_payload.created_by,
            created_at=current_timestamp_string,
            journal_lines=created_journal_line_objects,
        )

    def attempt_modify_posted_journal_entry(
        self,
        entry_identifier: str,
        modification_payload: Dict[str, Any]
    ) -> None:
        raise ImmutableLedgerModificationException(
            f"Prohibited operation: Journal entry '{entry_identifier}' has status 'POSTED' and is strictly immutable. "
            f"Accounting standards forbid in-place modifications. Please issue a reversing journal entry."
        )

    def reverse_journal_entry(
        self,
        target_entry_identifier: str,
        reversal_execution_date: date,
        reversal_reason_justification: str,
        authorized_operator_identifier: str = "SYSTEM"
    ) -> JournalEntryReadSchema:
        matched_target_entry = self.journal_entries_dataframe[
            self.journal_entries_dataframe["entry_id"] == target_entry_identifier
        ]
        if matched_target_entry.empty:
            raise KeyError(f"Target journal entry '{target_entry_identifier}' not found in ledger.")

        matched_target_lines = self.journal_lines_dataframe[
            self.journal_lines_dataframe["entry_id"] == target_entry_identifier
        ]
        if matched_target_lines.empty:
            raise ValueError(f"No journal lines found for target entry '{target_entry_identifier}'.")

        inverted_reversal_lines: List[JournalLineInsertionSchema] = []
        for _, line_row in matched_target_lines.iterrows():
            original_debit = self._quantize_monetary_decimal(line_row["debit"])
            original_credit = self._quantize_monetary_decimal(line_row["credit"])

            inverted_reversal_lines.append(
                JournalLineInsertionSchema(
                    account_code=int(line_row["account_code"]),
                    debit_amount=original_credit,
                    credit_amount=original_debit,
                    line_description=f"Reversal of {line_row['line_id']}: {reversal_reason_justification}",
                    cost_center_department_id=str(line_row["cost_center_department_id"]) if pd.notna(line_row["cost_center_department_id"]) else None,
                )
            )

        reversal_creation_payload = JournalEntryInsertionSchema(
            entry_date=reversal_execution_date,
            description=f"REVERSAL of {target_entry_identifier}: {reversal_reason_justification}",
            source_type="REVERSAL",
            source_id=target_entry_identifier,
            created_by=authorized_operator_identifier,
            journal_lines=inverted_reversal_lines,
        )

        return self.create_journal_entry(reversal_creation_payload)

    def calculate_account_balance_as_of_date(
        self,
        target_account_code: int,
        effective_as_of_date: date
    ) -> AccountBalanceQuerySchema:
        if target_account_code not in self.chart_of_accounts_lookup:
            raise NonExistentAccountCodeException(f"Account code {target_account_code} does not exist.")

        account_metadata = self.chart_of_accounts_lookup[target_account_code]
        account_name = str(account_metadata["account_name"])
        account_classification_type = str(account_metadata["account_type"])
        normal_balance_convention = str(account_metadata["normal_balance"]).upper()

        merged_ledger_dataframe = self.journal_lines_dataframe.merge(
            self.journal_entries_dataframe[["entry_id", "entry_date", "status"]],
            on="entry_id"
        )

        filtered_posted_lines = merged_ledger_dataframe[
            (merged_ledger_dataframe["account_code"] == target_account_code) &
            (merged_ledger_dataframe["status"] == "POSTED") &
            (pd.to_datetime(merged_ledger_dataframe["entry_date"]).dt.date <= effective_as_of_date)
        ]

        aggregated_total_debit = self._quantize_monetary_decimal(filtered_posted_lines["debit"].sum())
        aggregated_total_credit = self._quantize_monetary_decimal(filtered_posted_lines["credit"].sum())

        if normal_balance_convention == "DEBIT":
            net_balance = aggregated_total_debit - aggregated_total_credit
        else:
            net_balance = aggregated_total_credit - aggregated_total_debit

        return AccountBalanceQuerySchema(
            account_code=target_account_code,
            account_name=account_name,
            account_type=account_classification_type,
            normal_balance=normal_balance_convention,
            as_of_date=effective_as_of_date,
            total_debit_amount=aggregated_total_debit,
            total_credit_amount=aggregated_total_credit,
            net_account_balance=net_balance,
        )

    def post_monthly_payroll_run_to_ledger(
        self,
        payroll_run_identifier: str,
        posting_transaction_date: date,
        authorized_payroll_operator: str = "PAYROLL_SYSTEM"
    ) -> JournalEntryReadSchema:
        payroll_runs_file = self.data_directory_path / "payroll_runs.csv"
        payroll_items_file = self.data_directory_path / "payroll_items.csv"

        payroll_runs_dataframe = pd.read_csv(payroll_runs_file)
        payroll_items_dataframe = pd.read_csv(payroll_items_file)

        matched_run = payroll_runs_dataframe[payroll_runs_dataframe["run_id"] == payroll_run_identifier]
        if matched_run.empty:
            raise KeyError(f"Payroll run identifier '{payroll_run_identifier}' not found.")

        matched_items = payroll_items_dataframe[payroll_items_dataframe["run_id"] == payroll_run_identifier]
        if matched_items.empty:
            raise ValueError(f"No payroll items found for run '{payroll_run_identifier}'.")

        sum_gross_earnings = self._quantize_monetary_decimal(matched_items["gross_pay"].sum())
        sum_overtime_pay = self._quantize_monetary_decimal(matched_items["overtime_pay"].sum())
        sum_variable_bonus = self._quantize_monetary_decimal(matched_items["variable_pay"].sum())
        sum_regular_salaries = sum_gross_earnings - sum_overtime_pay - sum_variable_bonus

        sum_pf_employer_cost = self._quantize_monetary_decimal(matched_items["pf_employer"].sum())
        sum_esi_employer_cost = self._quantize_monetary_decimal(matched_items["esi_employer"].sum())

        sum_pf_employee_deduction = self._quantize_monetary_decimal(matched_items["pf_employee"].sum())
        sum_esi_employee_deduction = self._quantize_monetary_decimal(matched_items["esi_employee"].sum())
        sum_professional_tax_deduction = self._quantize_monetary_decimal(matched_items["professional_tax"].sum())
        sum_tds_tax_deduction = self._quantize_monetary_decimal(matched_items["tds"].sum())
        sum_other_deductions = self._quantize_monetary_decimal(matched_items["other_deductions"].sum())
        sum_net_take_home_pay = self._quantize_monetary_decimal(matched_items["net_pay"].sum())

        total_pf_liability_remittance = sum_pf_employee_deduction + sum_pf_employer_cost
        total_esi_liability_remittance = sum_esi_employee_deduction + sum_esi_employer_cost

        constructed_posting_lines: List[JournalLineInsertionSchema] = [
            JournalLineInsertionSchema(
                account_code=5001,
                debit_amount=sum_regular_salaries,
                credit_amount=Decimal("0.00"),
                line_description=f"Salaries & Wages for {payroll_run_identifier}",
            ),
        ]

        if sum_overtime_pay > Decimal("0.00"):
            constructed_posting_lines.append(
                JournalLineInsertionSchema(
                    account_code=5002,
                    debit_amount=sum_overtime_pay,
                    credit_amount=Decimal("0.00"),
                    line_description=f"Overtime Expense for {payroll_run_identifier}",
                )
            )

        if sum_variable_bonus > Decimal("0.00"):
            constructed_posting_lines.append(
                JournalLineInsertionSchema(
                    account_code=5003,
                    debit_amount=sum_variable_bonus,
                    credit_amount=Decimal("0.00"),
                    line_description=f"Incentives & Bonus for {payroll_run_identifier}",
                )
            )

        constructed_posting_lines.extend([
            JournalLineInsertionSchema(
                account_code=5004,
                debit_amount=sum_pf_employer_cost,
                credit_amount=Decimal("0.00"),
                line_description=f"Employer PF Contribution for {payroll_run_identifier}",
            ),
            JournalLineInsertionSchema(
                account_code=5005,
                debit_amount=sum_esi_employer_cost,
                credit_amount=Decimal("0.00"),
                line_description=f"Employer ESI Contribution for {payroll_run_identifier}",
            ),
            JournalLineInsertionSchema(
                account_code=2100,
                debit_amount=Decimal("0.00"),
                credit_amount=sum_net_take_home_pay,
                line_description=f"Net Salaries Payable to Employees for {payroll_run_identifier}",
            ),
            JournalLineInsertionSchema(
                account_code=2110,
                debit_amount=Decimal("0.00"),
                credit_amount=total_pf_liability_remittance,
                line_description=f"PF Payable (Employee + Employer) for {payroll_run_identifier}",
            ),
            JournalLineInsertionSchema(
                account_code=2120,
                debit_amount=Decimal("0.00"),
                credit_amount=total_esi_liability_remittance,
                line_description=f"ESI Payable (Employee + Employer) for {payroll_run_identifier}",
            ),
            JournalLineInsertionSchema(
                account_code=2130,
                debit_amount=Decimal("0.00"),
                credit_amount=sum_tds_tax_deduction,
                line_description=f"TDS on Salary Payable for {payroll_run_identifier}",
            ),
            JournalLineInsertionSchema(
                account_code=2140,
                debit_amount=Decimal("0.00"),
                credit_amount=sum_professional_tax_deduction,
                line_description=f"Professional Tax Payable for {payroll_run_identifier}",
            ),
        ])

        if sum_other_deductions > Decimal("0.00"):
            constructed_posting_lines.append(
                JournalLineInsertionSchema(
                    account_code=1300,
                    debit_amount=Decimal("0.00"),
                    credit_amount=sum_other_deductions,
                    line_description=f"Recovery of employee advances for {payroll_run_identifier}",
                )
            )

        payroll_entry_payload = JournalEntryInsertionSchema(
            entry_date=posting_transaction_date,
            description=f"Payroll Cost and Liability Accrual for Run {payroll_run_identifier}",
            source_type="PAYROLL_RUN",
            source_id=payroll_run_identifier,
            created_by=authorized_payroll_operator,
            journal_lines=constructed_posting_lines,
        )

        return self.create_journal_entry(payroll_entry_payload)

    def export_ledger_tables_to_csv_directory(self, destination_export_directory_path: Path) -> None:
        destination_export_directory_path.mkdir(parents=True, exist_ok=True)
        self.journal_entries_dataframe.to_csv(destination_export_directory_path / "journal_entries.csv", index=False)
        self.journal_lines_dataframe.to_csv(destination_export_directory_path / "journal_lines.csv", index=False)
        self.chart_of_accounts_dataframe.to_csv(destination_export_directory_path / "chart_of_accounts.csv", index=False)
