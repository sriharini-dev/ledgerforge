import os
import sys
import shutil
import sqlite3
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

BACKUP_DIR = PROJECT_ROOT / "backups"
BACKUP_DIR.mkdir(parents=True, exist_ok=True)

TABLES = [
    "departments",
    "roles",
    "employees",
    "employee_assignments",
    "salary_components",
    "salary_revisions",
    "salary_structures",
    "holidays",
    "leave_types",
    "leave_balances",
    "leave_requests",
    "attendance",
    "users",
    "tax_slabs",
    "tax_parameters",
    "statutory_rates",
    "payroll_runs",
    "payroll_items",
    "clients",
    "invoices",
    "invoice_items",
    "invoice_payments",
    "vendors",
    "expenses",
]

def backup_sqlite(source_path: Path, backup_path: Path):
    src_conn = sqlite3.connect(source_path)
    dst_conn = sqlite3.connect(backup_path)
    src_conn.backup(dst_conn)
    dst_conn.close()
    src_conn.close()

def restore_sqlite(backup_path: Path, fresh_path: Path):
    if fresh_path.exists():
        fresh_path.unlink()
    src_conn = sqlite3.connect(backup_path)
    dst_conn = sqlite3.connect(fresh_path)
    src_conn.backup(dst_conn)
    dst_conn.close()
    src_conn.close()

def run_backup_and_restore_verification():
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    source_db_file = PROJECT_ROOT / "ledgerforge.db"
    backup_file = BACKUP_DIR / f"ledgerforge_backup_{timestamp}.db"
    fresh_restored_file = BACKUP_DIR / f"fresh_restored_{timestamp}.db"

    print("=" * 75)
    print("TASK 18: AUTOMATED DATABASE BACKUP & RESTORE VERIFICATION")
    print("=" * 75)
    print(f"Source Database:   {source_db_file}")
    print(f"Backup File:       {backup_file}")
    print(f"Fresh Restored DB: {fresh_restored_file}\n")

    print("[1/3] Creating atomic backup...")
    backup_sqlite(source_db_file, backup_file)
    print(f"Backup created successfully ({backup_file.stat().st_size} bytes).\n")

    print("[2/3] Restoring backup into a fresh, empty database...")
    restore_sqlite(backup_file, fresh_restored_file)
    print(f"Restoration completed into fresh database.\n")

    print("[3/3] Comparing row counts across all 24 enterprise tables...")
    print("-" * 75)
    print(f"{'Table Name':<28} | {'Source Count':<12} | {'Restored Count':<14} | {'Status'}")
    print("-" * 75)

    source_conn = sqlite3.connect(source_db_file)
    restored_conn = sqlite3.connect(fresh_restored_file)
    all_matched = True

    for tbl in TABLES:
        try:
            s_count = source_conn.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
        except Exception:
            s_count = 0
        try:
            r_count = restored_conn.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
        except Exception:
            r_count = 0

        match = (s_count == r_count)
        if not match:
            all_matched = False
        status_str = "MATCH [OK]" if match else "MISMATCH [FAIL]"
        print(f"{tbl:<28} | {s_count:<12} | {r_count:<14} | {status_str}")

    source_conn.close()
    restored_conn.close()

    print("=" * 75)
    if all_matched:
        print("[SUCCESS] Restore verification PASSED! All row counts match exactly!")
    else:
        print("[ERROR] Restore verification FAILED! Discrepancy detected!")
    print("=" * 75)
    return all_matched

if __name__ == "__main__":
    success = run_backup_and_restore_verification()
    sys.exit(0 if success else 1)
