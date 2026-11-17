from decimal import Decimal, ROUND_HALF_UP
from datetime import date
from pathlib import Path
from typing import Dict, List, Any, Optional, Union
import pandas as pd

from app.schemas.financial_report_schema import (
    TrialBalanceLineItemSchema,
    TrialBalanceReportSchema,
    ProfitAndLossItemSchema,
    ProfitAndLossReportSchema,
    BalanceSheetItemSchema,
    BalanceSheetReportSchema,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
CANONICAL_DATA_DIRECTORY = Path(r"D:\growmar\Python Developer-20261020T070723Z-1-001\Python Developer\03_Data\csv")
FALLBACK_DATA_DIRECTORY = PROJECT_ROOT / "data" / "csv"
TWO_DECIMAL_PLACES = Decimal("0.01")


class FinancialReportService:
    def __init__(self, data_directory_path: Optional[Path] = None):
        if data_directory_path and data_directory_path.exists():
            self.data_directory_path = data_directory_path
        elif CANONICAL_DATA_DIRECTORY.exists():
            self.data_directory_path = CANONICAL_DATA_DIRECTORY
        else:
            self.data_directory_path = FALLBACK_DATA_DIRECTORY
        self._load_datasets()

    def _load_datasets(self) -> None:
        target_dir = self.data_directory_path
        coa_file = target_dir / "chart_of_accounts.csv"
        entries_file = target_dir / "journal_entries.csv"
        lines_file = target_dir / "journal_lines.csv"

        if coa_file.exists() and entries_file.exists() and lines_file.exists():
            self.coa_df = pd.read_csv(coa_file)
            self.entries_df = pd.read_csv(entries_file)
            self.lines_df = pd.read_csv(lines_file)
            self.entries_df["entry_date_dt"] = pd.to_datetime(self.entries_df["entry_date"]).dt.date
            self.coa_lookup: Dict[int, Dict[str, Any]] = self.coa_df.set_index("account_code").to_dict(orient="index")
        else:
            self.coa_df = pd.DataFrame()
            self.entries_df = pd.DataFrame()
            self.lines_df = pd.DataFrame()
            self.coa_lookup = {}

    @staticmethod
    def _to_decimal(val: Union[Decimal, float, int, str, None]) -> Decimal:
        if val is None or pd.isna(val):
            return Decimal("0.00")
        if not isinstance(val, Decimal):
            val = Decimal(str(val))
        return val.quantize(TWO_DECIMAL_PLACES, rounding=ROUND_HALF_UP)

    def _get_filtered_lines(
        self,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        as_of_date: Optional[date] = None,
    ) -> pd.DataFrame:
        merged = self.lines_df.merge(
            self.entries_df[["entry_id", "entry_date_dt", "status"]],
            on="entry_id",
            how="inner",
        )

        if "status" in merged.columns:
            merged = merged[merged["status"] == "POSTED"]

        if start_date is not None:
            merged = merged[merged["entry_date_dt"] >= start_date]

        if end_date is not None:
            merged = merged[merged["entry_date_dt"] <= end_date]

        if as_of_date is not None:
            merged = merged[merged["entry_date_dt"] <= as_of_date]

        return merged

    def generate_trial_balance(
        self,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> TrialBalanceReportSchema:
        filtered_lines = self._get_filtered_lines(start_date=start_date, end_date=end_date)

        grouped = filtered_lines.groupby("account_code")[["debit", "credit"]].sum().reset_index()
        account_map = grouped.set_index("account_code").to_dict(orient="index")

        line_items: List[TrialBalanceLineItemSchema] = []
        total_debit = Decimal("0.00")
        total_credit = Decimal("0.00")

        for _, account in self.coa_df.iterrows():
            ac_code = int(account["account_code"])
            ac_name = str(account["account_name"])
            ac_type = str(account["account_type"])
            is_group_flag = str(account.get("is_group", "N")).upper() == "Y"

            if is_group_flag:
                continue

            act_data = account_map.get(ac_code, {"debit": 0.0, "credit": 0.0})
            debit_amt = self._to_decimal(act_data["debit"])
            credit_amt = self._to_decimal(act_data["credit"])

            if debit_amt > Decimal("0.00") or credit_amt > Decimal("0.00"):
                total_debit += debit_amt
                total_credit += credit_amt
                line_items.append(
                    TrialBalanceLineItemSchema(
                        account_code=ac_code,
                        account_name=ac_name,
                        account_type=ac_type,
                        is_group=is_group_flag,
                        debit=debit_amt,
                        credit=credit_amt,
                    )
                )

        diff = (total_debit - total_credit).quantize(TWO_DECIMAL_PLACES, rounding=ROUND_HALF_UP)
        is_balanced = abs(diff) < Decimal("0.01")

        return TrialBalanceReportSchema(
            start_date=start_date,
            end_date=end_date,
            total_debit=total_debit,
            total_credit=total_credit,
            is_balanced=is_balanced,
            difference=diff,
            accounts_count=len(line_items),
            line_items=line_items,
        )

    def export_trial_balance_csv(
        self,
        output_file_path: Union[str, Path],
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> Path:
        tb_report = self.generate_trial_balance(start_date=start_date, end_date=end_date)
        records = [
            {
                "account_code": item.account_code,
                "debit": float(item.debit),
                "credit": float(item.credit),
            }
            for item in tb_report.line_items
        ]
        df = pd.DataFrame(records)
        target_path = Path(output_file_path)
        target_path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(target_path, index=False)
        return target_path

    def generate_profit_and_loss(
        self,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> ProfitAndLossReportSchema:
        filtered_lines = self._get_filtered_lines(start_date=start_date, end_date=end_date)
        merged = filtered_lines.merge(
            self.coa_df[["account_code", "account_name", "account_type", "is_group"]],
            on="account_code",
            how="inner",
        )

        leaf_lines = merged[merged["is_group"].fillna("N").str.upper() != "Y"]

        revenue_items: List[ProfitAndLossItemSchema] = []
        expense_items: List[ProfitAndLossItemSchema] = []

        total_revenue = Decimal("0.00")
        total_expenses = Decimal("0.00")

        grouped = leaf_lines.groupby(["account_code", "account_name", "account_type"])[["debit", "credit"]].sum().reset_index()

        for _, row in grouped.iterrows():
            ac_code = int(row["account_code"])
            ac_name = str(row["account_name"])
            ac_type = str(row["account_type"]).upper()
            debit = float(row["debit"])
            credit = float(row["credit"])

            if ac_type == "INCOME":
                amount = self._to_decimal(credit - debit)
                revenue_items.append(
                    ProfitAndLossItemSchema(
                        account_code=ac_code,
                        account_name=ac_name,
                        amount=amount,
                    )
                )
                total_revenue += amount
            elif ac_type == "EXPENSE":
                amount = self._to_decimal(debit - credit)
                expense_items.append(
                    ProfitAndLossItemSchema(
                        account_code=ac_code,
                        account_name=ac_name,
                        amount=amount,
                    )
                )
                total_expenses += amount

        net_profit = (total_revenue - total_expenses).quantize(TWO_DECIMAL_PLACES, rounding=ROUND_HALF_UP)

        return ProfitAndLossReportSchema(
            start_date=start_date,
            end_date=end_date,
            total_revenue=total_revenue,
            total_expenses=total_expenses,
            net_profit=net_profit,
            revenue_items=revenue_items,
            expense_items=expense_items,
        )

    def generate_balance_sheet(
        self,
        as_of_date: Optional[date] = None,
    ) -> BalanceSheetReportSchema:
        filtered_lines = self._get_filtered_lines(as_of_date=as_of_date)
        merged = filtered_lines.merge(
            self.coa_df[["account_code", "account_name", "account_type", "is_group"]],
            on="account_code",
            how="inner",
        )

        leaf_lines = merged[merged["is_group"].fillna("N").str.upper() != "Y"]

        pnl_report = self.generate_profit_and_loss(end_date=as_of_date)
        current_profit = pnl_report.net_profit

        asset_items: List[BalanceSheetItemSchema] = []
        liability_items: List[BalanceSheetItemSchema] = []
        equity_items: List[BalanceSheetItemSchema] = []

        total_assets = Decimal("0.00")
        total_liabilities = Decimal("0.00")
        total_equity = Decimal("0.00")

        grouped = leaf_lines.groupby(["account_code", "account_name", "account_type"])[["debit", "credit"]].sum().reset_index()

        for _, row in grouped.iterrows():
            ac_code = int(row["account_code"])
            ac_name = str(row["account_name"])
            ac_type = str(row["account_type"]).upper()
            debit = float(row["debit"])
            credit = float(row["credit"])

            if ac_type == "ASSET":
                amt = self._to_decimal(debit - credit)
                asset_items.append(
                    BalanceSheetItemSchema(
                        account_code=ac_code,
                        account_name=ac_name,
                        amount=amt,
                    )
                )
                total_assets += amt
            elif ac_type == "LIABILITY":
                amt = self._to_decimal(credit - debit)
                liability_items.append(
                    BalanceSheetItemSchema(
                        account_code=ac_code,
                        account_name=ac_name,
                        amount=amt,
                    )
                )
                total_liabilities += amt
            elif ac_type == "EQUITY":
                amt = self._to_decimal(credit - debit)
                equity_items.append(
                    BalanceSheetItemSchema(
                        account_code=ac_code,
                        account_name=ac_name,
                        amount=amt,
                    )
                )
                total_equity += amt

        total_liab_and_equity = (total_liabilities + total_equity + current_profit).quantize(TWO_DECIMAL_PLACES, rounding=ROUND_HALF_UP)
        diff = (total_assets - total_liab_and_equity).quantize(TWO_DECIMAL_PLACES, rounding=ROUND_HALF_UP)
        is_balanced = abs(diff) < Decimal("0.01")

        return BalanceSheetReportSchema(
            as_of_date=as_of_date,
            total_assets=total_assets,
            total_liabilities=total_liabilities,
            total_equity=total_equity,
            current_period_profit=current_profit,
            total_liabilities_and_equity=total_liab_and_equity,
            is_balanced=is_balanced,
            difference=diff,
            asset_items=asset_items,
            liability_items=liability_items,
            equity_items=equity_items,
        )
