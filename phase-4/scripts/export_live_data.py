import os
import sys
import shutil
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.database import database_engine

DB_TABLES = [
    "employees",
    "invoices",
    "payroll_runs",
    "payroll_items",
]

LEDGER_FILES = [
    "journal_entries.csv",
    "journal_lines.csv",
    "chart_of_accounts.csv",
]

def export_live_database_tables(target_directory: str = None) -> str:
    if target_directory is None:
        target_directory = str(PROJECT_ROOT / "data" / "live_export")
    os.makedirs(target_directory, exist_ok=True)
    print(f"Exporting live data tables to: {target_directory}")

    for table_name in DB_TABLES:
        dataframe = pd.read_sql_table(table_name, con=database_engine)
        csv_destination = os.path.join(target_directory, f"{table_name}.csv")
        dataframe.to_csv(csv_destination, index=False)
        print(f"Exported database table {table_name}: {len(dataframe)} rows -> {csv_destination}")

    source_exports_dir = PROJECT_ROOT / "data" / "exports"
    for file_name in LEDGER_FILES:
        src = source_exports_dir / file_name
        dst = os.path.join(target_directory, file_name)
        if src.exists():
            shutil.copy2(src, dst)
            print(f"Exported ledger record {file_name} -> {dst}")

    print("Live export completed successfully.")
    return target_directory

if __name__ == "__main__":
    out_dir = sys.argv[1] if len(sys.argv) > 1 else None
    export_live_database_tables(out_dir)
