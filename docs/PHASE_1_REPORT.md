# Phase 1: Foundation Report (Days 1 to 5)

**Student / Engineer Name:** Sriharini  
**Track:** Python Developers Track (Aura Workforce by Growmar)  
**Project:** LedgerForge (`ledgerforge`)  
**Phase:** Phase 1 — Foundation  
**GitHub Repository:** [https://github.com/sriharini-dev/ledgerforge](https://github.com/sriharini-dev/ledgerforge)  
**Git Tag:** `phase-1`  
**Date:** October 23, 2026  

---

## 1. Phase 1 Tasks Completion Table

| Task ID | Day | Objective | Status | Evidence / Artifact |
| :---: | :---: | :--- | :---: | :--- |
| **Task 1** | Day 1 | Setup workspace, FastAPI server, run first API | ✅ **DONE** | Swagger `/docs` working, `/departments` returns 11 depts, `v0.0.1` tagged |
| **Task 2** | Day 2 | Database models, Alembic migrations, ER diagram | ✅ **DONE** | Migration `23117478efaa`, Mermaid ER diagram in `docs/er_diagram.md` |
| **Task 3** | Day 3 | Seeder script, atomic transactions, row count validation | ✅ **DONE** | `scripts/seed.py`, 100% exact row matches, 5/5 Validation Vault PASS |
| **Task 4** | Day 4 | Employee REST APIs (CRUD, search, pagination, soft delete) | ✅ **DONE** | `app/routers/employees.py`, `app/services/employee_service.py`, 14 tests pass |
| **Task 5** | Day 5 | Salary structures & revisions, effective-dating engine | ✅ **DONE** | `app/services/salary_service.py`, `tests/test_salary.py`, 8 boundary tests pass |

---

## 2. Proof of Correctness & Test Results

### A. Full Automated Test Suite (`pytest -v`)
```text
============================= test session starts =============================
platform win32 -- Python 3.12.10, pytest-8.3.3
rootdir: D:\growmar\ledgerforge
collected 27 items

tests/test_departments.py::test_departments_returns_list PASSED          [  3%]
tests/test_departments.py::test_departments_count_is_11 PASSED           [  7%]
tests/test_employees.py::test_get_employees_paginated_default_page_and_size PASSED [ 11%]
tests/test_employees.py::test_get_employees_paginated_custom_slice PASSED [ 14%]
tests/test_employees.py::test_get_employees_privacy_omits_sensitive_date_of_birth PASSED [ 18%]
tests/test_employees.py::test_get_employees_search_by_name PASSED        [ 22%]
tests/test_employees.py::test_get_employees_search_case_insensitivity PASSED [ 25%]
tests/test_employees.py::test_get_employees_department_filter PASSED     [ 29%]
tests/test_employees.py::test_get_single_employee_success_includes_date_of_birth PASSED [ 33%]
tests/test_employees.py::test_get_single_employee_unknown_id_returns_404 PASSED [ 37%]
tests/test_employees.py::test_create_employee_success_returns_201 PASSED [ 40%]
tests/test_employees.py::test_create_employee_bad_email_returns_422 PASSED [ 44%]
tests/test_employees.py::test_patch_employee_updates_fields PASSED       [ 48%]
tests/test_employees.py::test_soft_delete_preserves_row_and_sets_exit_date PASSED [ 51%]
tests/test_employees.py::test_get_manager_team_returns_direct_reports PASSED [ 55%]
tests/test_employees.py::test_get_manager_team_unknown_manager_returns_404 PASSED [ 59%]
tests/test_health.py::test_health_returns_ok PASSED                      [ 62%]
tests/test_salary.py::TestSalaryBoundaryDates::test_transition_boundary_day_before_and_day_of PASSED [ 66%]
tests/test_salary.py::TestSalaryBoundaryDates::test_dec_31_vs_jan_1_calendar_year_boundary PASSED [ 70%]
tests/test_salary.py::TestSalaryBoundaryDates::test_query_date_prior_to_joining PASSED [ 74%]
tests/test_salary.py::TestSalaryBoundaryDates::test_open_ended_current_structure PASSED [ 77%]
tests/test_salary.py::TestSalaryRevisionEngine::test_atomic_revise_salary_flow PASSED [ 81%]
tests/test_salary.py::TestSalaryAPIEndpoints::test_get_current_salary_success PASSED [ 85%]
tests/test_salary.py::TestSalaryAPIEndpoints::test_get_current_salary_nonexistent_employee PASSED [ 88%]
tests/test_salary.py::TestSalaryAPIEndpoints::test_get_salary_history PASSED [ 92%]
tests/test_seed.py::test_seeder_populates_exact_target_row_counts PASSED [ 96%]
tests/test_seed.py::test_seeder_is_idempotent_when_executed_consecutively PASSED [100%]

======================== 27 passed, 1 warning in 13.70s ========================
```

### B. Validation Vault Verification (`verify_ledgerforge.py checks`)
```text
PASS  Every journal entry balances  -  debits-credits=0.0, unbalanced entries=0
PASS  Payroll equals ledger, every month  -  largest monthly difference=0.00
PASS  Receivables equal open invoices  -  ledger 1100=139,394,278.00, open (sent/overdue/part-paid) invoices=139,394,278.00
PASS  Payroll employees exist  -  payroll rows with unknown employee=0
PASS  Nobody is paid after leaving  -  payroll rows after exit_date=0

5/5 checks passed
```

### C. Seed Verification Counts (CSV vs Database)
```text
=================================================================
Table Name                | CSV Count  | DB Count   | Status
-----------------------------------------------------------------
departments               | 11         | 11         | MATCH [OK]
roles                     | 58         | 58         | MATCH [OK]
employees                 | 745        | 745        | MATCH [OK]
employee_assignments      | 1606       | 1606       | MATCH [OK]
salary_components         | 14         | 14         | MATCH [OK]
salary_revisions          | 2459       | 2459       | MATCH [OK]
salary_structures         | 12295      | 12295      | MATCH [OK]
=================================================================
```

---

## 3. What I Learned (In My Own Words)
1. **Effective-Dating Logic:** Why salaries must be temporal records (`effective_from`, `effective_to`) rather than simple column updates, so historical audits can recreate an exact payslip on any past date.
2. **Atomic Seeding & Database Migrations:** Using Alembic versioning to track schema evolutions and ACID transactions to guarantee all-or-nothing data ingestion.
3. **Enterprise Clean Architecture:** Organizing code into a 3-tier structure (Routers for HTTP/REST, Services for business calculations, Models for SQLAlchemy mapping) keeping endpoints lightweight and easily testable.

---

## 4. Problems Encountered & How I Solved Them
* **Problem 1: Boundary Date Queries (Dec 31 vs. Jan 1):**  
  * *Solution:* Built inclusive interval matching (`effective_from <= query_date` AND `(effective_to IS NULL OR effective_to >= query_date)`), ensuring zero overlapping or missing dates.
* **Problem 2: Currency Precision:**  
  * *Solution:* Enforced `Decimal` for all financial figures (Basic, HRA, annual fixed, and percentages) to eliminate floating-point rounding errors.
* **Problem 3: Router Bloat:**  
  * *Solution:* Extracted queries and business rules into `app/services/employee_service.py` and `app/services/salary_service.py` to achieve professional layered architecture.

---

## 5. Plan for Phase 2 (Attendance & Leave Engine)
* **Tasks 6 to 9 (Week 2):**
  1. Model attendance records and holiday calendars (`attendance.csv`, `holidays.csv`).
  2. Implement leave policy and leave balance engine (`leave_types.csv`, `leave_balances.csv`, `leave_requests.csv`).
  3. Compute payable days per month (Working Days = Calendar Days - LOP - Unapproved Leaves).
  4. Write comprehensive tests and verify with the Validation Vault.
