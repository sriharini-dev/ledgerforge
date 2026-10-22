# 📋 Task 3: Implementation & Phase Plan

**Project:** LedgerForge  
**Task:** LF-03 — Load the Whole Company with One Safe Command  
**Branch:** `sriharini/task_3_00`  

---

## 🎯 1. Objective

Design and implement a single-command, production-grade data loader (`scripts/seed.py`) that:
1. Reads raw organizational datasets from CSV files using `pandas`.
2. Normalizes data types (string dates to `datetime.date`, `NaN` to `None`, salary numbers to `Decimal`).
3. Enforces dependency-ordered loading to satisfy all foreign key constraints.
4. Executes inside an atomic database transaction (All-or-Nothing / ACID).
5. Provides **idempotency** (can be re-run indefinitely without duplicating rows).
6. Automatically compares database row counts against CSV source counts and prints a verification summary table.
7. Passes all official integrity checks in `verify_ledgerforge.py`.

---

## 🏗️ 2. Core Technical Architecture

### A. Table Dependency & Ordering Strategy

Foreign keys dictate that a parent record must exist in the database before any child record references it:

```
Insertion Order (Parents First):
  1. departments           (Root parent: no foreign keys)
  2. roles                 (References departments.department_id)
  3. employees             (References departments.department_id, roles.role_id, employees.manager_id)
  4. employee_assignments  (References employees, departments, roles, managers)

Deletion Order (Children First):
  1. employee_assignments  (Delete children first)
  2. employees
  3. roles
  4. departments           (Delete root parent last)
```

### B. Transactional Safety & Idempotency Guarantee
* **Atomic Transaction:** The entire seeding operation runs within `session.begin()`. If row 744 fails, all previous inserts roll back automatically.
* **Idempotent Cleanup:** Running the command clears the tables first in reverse order, ensuring that multiple runs produce the exact same deterministic state.

---

## 📊 3. Target Verification Metrics

| Target Table | Source CSV File | Expected Row Count | Primary Key | Key Foreign Keys |
|---|---|---|---|---|
| **`departments`** | `departments.csv` | **11** | `department_id` | *None* |
| **`roles`** | `roles.csv` | **58** | `role_id` | `department_id` ➡️ `departments` |
| **`employees`** | `employees.csv` | **745** | `employee_id` | `department_id`, `role_id`, `manager_id` |
| **`employee_assignments`** | `employee_assignments.csv` | **1,606** | `assignment_id` | `employee_id`, `department_id`, `role_id`, `manager_id` |

---

## 🗺️ 4. Phase-by-Phase Roadmap

### 🔹 Phase 1: Environment & Dependency Setup (Current)
* [x] Create feature branch `sriharini/task_3_00` from `main`.
* [x] Add `pandas>=2.0.0` to `requirements.txt` and install in virtual environment.
* [x] Document the Task 3 execution plan in `docs/TASK_3_PLAN.md`.
* [ ] Commit and push Phase 1 deliverables to GitHub.

### 🔹 Phase 2: Seeder Engine Implementation (`scripts/seed.py`)
* [ ] Implement path resolution to locate the source CSV directory (`03_Data/csv`).
* [ ] Implement data type sanitization:
  * Parse date strings (`YYYY-MM-DD`) into native Python `datetime.date`.
  * Replace pandas `NaN` / empty strings with Python `None` (SQL `NULL`).
  * Cast salary bands into Python `Decimal` for exact monetary precision.
* [ ] Implement reverse-order table clearing and forward-order table loading.
* [ ] Wrap the process in a single SQLAlchemy database transaction.

### 🔹 Phase 3: Count Verification & Idempotency Testing
* [ ] Query the database post-seed and generate a CLI verification table comparing CSV rows with DB rows.
* [ ] **First Execution:** Run `python -m scripts.seed` and verify all 4 tables match expected counts.
* [ ] **Second Execution (Idempotency Test):** Re-run the command immediately to confirm row counts remain unchanged (745 employees, not 1,490).

### 🔹 Phase 4: Validation Vault Execution & Final Documentation
* [ ] Run official validation:
  ```bash
  python verify_ledgerforge.py checks
  ```
* [ ] Verify that all 5 integrity checks PASS:
  1. *Every journal entry balances*
  2. *Payroll equals ledger, every month*
  3. *Receivables equal open invoices*
  4. *Payroll employees exist*
  5. *Nobody is paid after leaving*
* [ ] Document check explanations and CLI outputs in `docs/TASK_3_REPORT.md`.
* [ ] Merge `sriharini/task_3_00` into `main` and push to GitHub.
