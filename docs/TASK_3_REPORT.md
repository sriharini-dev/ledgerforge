# 📋 Day 3 / Task 3 Report: One-Command Company Data Loader

**Project:** LedgerForge  
**Task:** LF-03 — Load the Whole Company with One Safe Command  
**Branch:** `sriharini/task_3_05`  

---

## 1. Loading Order & Foreign Key Dependency Hierarchy

Foreign keys enforce referential integrity. In a relational database, parent rows must exist before child rows can reference them.

### A. Insertion Order (Dependency Order)
1. **`departments`** (11 rows) — Base parent entity with no foreign key dependencies.
2. **`roles`** (58 rows) — References `departments.department_id`.
3. **`employees`** (745 rows) — References `departments.department_id`, `roles.role_id`, and `employees.manager_id`.
4. **`employee_assignments`** (1,606 rows) — References `employees.employee_id`, `departments.department_id`, `roles.role_id`, and `employees.manager_id`.

### B. Deletion / Cleanup Order (Reverse Dependency Order)
When clearing tables prior to re-seeding, children must be deleted before parents to prevent foreign key constraint violations:
1. `employee_assignments`
2. `employees`
3. `roles`
4. `departments`

---

## 2. Seeder Execution Evidence: Count Verification Table

Command executed:
```bash
python -m scripts.seed
```

### CLI Output:
```text
=================================================================
[SEED] LedgerForge - Company Data Seeder (Task 3)
=================================================================
Source Data Directory: D:\growmar\Python Developer-20261020T070723Z-1-001\Python Developer\03_Data\csv

[TRANSACTION] Initializing atomic database transaction (All-or-Nothing / ACID)...
[1/2] Clearing existing tables in reverse dependency order (Children -> Parents)...
   [-] Purging table: employee_assignments...
   [-] Purging table: employees...
   [-] Purging table: roles...
   [-] Purging table: departments...

[2/2] Loading tables in forward dependency order (Parents -> Children)...
   [+] Loaded 11 departments
   [+] Loaded 58 roles
   [+] Loaded 745 employees
   [+] Loaded 1606 employee assignments

[TRANSACTION] Committing atomic transaction to persistent database...
[TRANSACTION] Atomic transaction successfully committed. All tables populated safely.

=================================================================
SEED VERIFICATION TABLE: CSV vs DATABASE
=================================================================
Table Name                | CSV Count  | DB Count   | Status
-----------------------------------------------------------------
departments               | 11         | 11         | MATCH [OK]
roles                     | 58         | 58         | MATCH [OK]
employees                 | 745        | 745        | MATCH [OK]
employee_assignments      | 1606       | 1606       | MATCH [OK]
=================================================================
[SUCCESS] All database tables match CSV source files exactly!
=================================================================
```

---

## 3. Idempotency Proof (Safe to Run Twice)

The seeder command was executed consecutively twice and asserted via automated pytest test (`tests/test_seed.py`):

```text
Run 1: Total employees = 745 | Total assignments = 1,606
Run 2: Total employees = 745 | Total assignments = 1,606
Status: Idempotent - Counts do not double or change across multiple runs.
```

Automated Pytest Output:
```text
tests/test_seed.py::test_seeder_populates_exact_target_row_counts PASSED          [ 50%]
tests/test_seed.py::test_seeder_is_idempotent_when_executed_consecutively PASSED [100%]
============================== 2 passed in 8.21s ==============================
```

---

## 4. Official Validation Vault: Integrity Checks

Command executed from `04_Validation_Vault`:
```bash
python verify_ledgerforge.py checks
```

### Official Output:
```text
PASS  Every journal entry balances  -  debits-credits=0.0, unbalanced entries=0
PASS  Payroll equals ledger, every month  -  largest monthly difference=0.00
PASS  Receivables equal open invoices  -  ledger 1100=139,394,278.00, open (sent/overdue/part-paid) invoices=139,394,278.00
PASS  Payroll employees exist  -  payroll rows with unknown employee=0
PASS  Nobody is paid after leaving  -  payroll rows after exit_date=0

5/5 checks passed
```

---

## 5. What Each of the Five Integrity Checks Protects

1. **Check 1: Every journal entry balances (`debits - credits = 0.0`)**
   * *Protection:* Enforces the foundational double-entry accounting equation ($Assets = Liabilities + Equity$). Prevents unbalanced or corrupted ledger postings across financial journals.
2. **Check 2: Payroll equals ledger, every month (`monthly difference = 0.00`)**
   * *Protection:* Ensures total employer payroll cost recorded in the payroll engine reconciles 1:1 with general ledger accounts 5001–5005. Prevents unrecorded or missing payroll liabilities.
3. **Check 3: Receivables equal open invoices (`ledger 1100 = open invoice balance`)**
   * *Protection:* Audits accounts receivable. Guarantees that unpaid/partially paid customer invoices match the ledger balance in account 1100, preventing ghost invoices or revenue discrepancies.
4. **Check 4: Payroll employees exist (`unknown employee = 0`)**
   * *Protection:* Verifies that every employee receiving a paycheck is an authentic, registered employee in the `employees` table. Prevents phantom employee payroll fraud.
5. **Check 5: Nobody is paid after leaving (`payroll rows after exit_date = 0`)**
   * *Protection:* Checks employee tenure. Prevents wage payments from being disbursed for periods starting after an employee's recorded `exit_date`.

---

## 6. Completion Checklist

- [x] **Counts match the CSVs:** Exactly 11 departments, 58 roles, 745 employees, and 1,606 assignments loaded.
- [x] **Running the loader twice gives the same result:** Idempotent transactional clearing and loading verified.
- [x] **A failed load leaves no half-loaded table:** Enclosed in atomic `execute_atomic_all_or_nothing_seeding_transaction()` with automated rollback.
- [x] **All five checks explained:** Detailed business protection rationale documented for each integrity rule.
- [x] **5/5 checks passed:** Official validation tool passed with zero failures.
