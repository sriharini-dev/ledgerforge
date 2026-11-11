# Task 4 Report: Open the Doors — Employee & Team APIs (LF-04)

**Project:** LedgerForge (`ledgerforge`)  
**Task Identifier:** LF-04 (Task 4)  
**Date:** October 22, 2026  
**Status:** Completed & Fully Verified  

---

## 1. Executive Summary

In Task 4, we built the official RESTful workforce management API layer for LedgerForge using FastAPI, Pydantic v2 schemas, and SQLAlchemy 2.0 ORM. This allows client applications, frontend dashboards, and third-party systems to securely query, paginate, search, create, update, and offboard employees.

### Key Milestones Delivered:
1. **Pydantic Validation Schemas:** Robust incoming data validation (`EmployeeCreate`, `EmployeeUpdate`) and outgoing responses (`EmployeeListItemResponse`, `EmployeeDetailResponse`, `PaginatedEmployeeResponse`).
2. **Data Privacy Protection:** Complete omission of sensitive attributes (`date_of_birth`) in directory listings to prevent data breaches.
3. **1-Indexed Pagination:** High-performance pagination with deterministic sorting, metadata (`total_count`, `total_pages`, `page`, `page_size`), and SQL offset calculation.
4. **Keyword Search & Department Filtering:** Case-insensitive multi-field search across `first_name`, `last_name`, `full_name`, and `work_email`, combined with exact department filtering.
5. **Single Employee CRUD:** Full profile retrieval (`GET /employees/{id}`), auto-ID creation with conflict checking (`POST /employees`), and partial updates (`PATCH /employees/{id}`).
6. **Compliant Soft Deletion:** Implemented immutable audit trail offboarding that records `exit_date` and `Resigned` status while keeping database rows intact.
7. **Manager Team Hierarchy:** Endpoint (`GET /employees/{id}/team`) returning direct reporting subordinates.
8. **Automated Test Suite:** 14 unit and integration tests passing with 100% success rate.

---

## 2. API Endpoints Specification

| HTTP Method | Route | Description | Status Code |
| :--- | :--- | :--- | :--- |
| `GET` | `/employees` | List employees with pagination, search keyword, and department filter. | `200 OK` |
| `GET` | `/employees/{id}` | Retrieve complete profile for a single employee (includes sensitive fields). | `200 OK` / `404 Not Found` |
| `POST` | `/employees` | Create a new employee with automatic ID generation (`EMP-XXXX`). | `201 Created` / `422 Unprocessable` |
| `PATCH` | `/employees/{id}` | Partially update existing employee fields. | `200 OK` / `404 Not Found` |
| `DELETE` | `/employees/{id}` | Soft delete employee by setting `exit_date` and `Resigned` status. | `200 OK` / `404 Not Found` |
| `GET` | `/employees/{id}/team` | Retrieve direct reporting subordinates working under a manager. | `200 OK` / `404 Not Found` |

---

## 3. Core Architectural Questions & Decisions

### A. Why Payroll Requires Historical Employee Records (Soft Delete Rationale)
> **Question:** *Build a delete that sets exit_date instead of removing the row. Write down why payroll needs history.*

**Architectural Rationale:**
In financial accounting and enterprise ERP architectures (such as Task 5's upcoming payroll engine), hard deleting (`DELETE FROM employees`) an employee row is catastrophic for three major reasons:

1. **Foreign Key Integrity in Payroll Registers:**  
   Every historical payroll run references `employee_id`. If an employee who worked from 2021 to 2024 is deleted from the database in 2026, foreign key constraints will either block the deletion or cascade and destroy all past salary payments, bonus disbursements, and tax deductions associated with that employee.
2. **Statutory Tax & Audit Compliance:**  
   Tax authorities (such as the EPFO, Income Tax Department, IRS, and HMRC) legally mandate companies to maintain 7 to 10 years of immutable payroll ledgers. Deleting employees erases historical compensation evidence, rendering company tax filings unverifiable.
3. **General Ledger Balance Sheet Invariance:**  
   Past payroll runs are balanced against journal ledger accounts (e.g., Account 1100 Receivables, Account 2000 Payroll Liabilities). Deleting employees creates orphaned debit/credit transactions, permanently unbalancing company financial statements.

**Implementation:** When `DELETE /employees/{employee_id}` is invoked, LedgerForge executes an update:
* `exit_date = date.today()`
* `employment_status = "Resigned"`
* `exit_type = "Voluntary Resignation"`
* `exit_reason = "Employee offboarded via API soft delete endpoint"`

The database row remains fully intact for all past and future accounting references.

---

### B. Manager's Team Endpoint: Active vs. Exited Employees Decision
> **Question:** *Think for yourself: Should a manager's team endpoint include people who left? Decide, and write why.*

**Architectural Decision:**
* **Default Behavior:** By default, `GET /employees/{id}/team` **EXCLUDES** people who have left (`exit_date IS NOT NULL`).
* **Optional Flag:** Clients may supply `?include_inactive=true` if they require historical team alumni records.

**Why:**
1. **Operational Relevance:** When an engineering manager, HR director, or project lead checks their "Team" on their daily dashboard, they need to see people who are currently available for task delegation, performance reviews, 1-on-1 meetings, and shift scheduling. Showing departed employees would cause confusion in daily operations.
2. **Access Control & Security:** In enterprise systems, managers often manage access permissions for their teams. If exited employees appear as active team members, automated access provisioning tools could erroneously keep enterprise system accesses open.
3. **Audit Flexibility:** By providing the query parameter `include_inactive=true`, HR administrators and auditors can still inspect historical management structures without cluttering operational views.

---

## 4. Completion Checklist Verification

- [x] **Unknown ID gives 404:** Verified with `GET /employees/EMP-9999` and `GET /employees/EMP-9999/team`.
- [x] **Bad input gives 422:** Verified with invalid email syntax in `POST /employees`.
- [x] **Search and pagination work:** Verified with `?page=1&page_size=20`, `?search=Ganesh`, and `?department_id=D01`.
- [x] **No sensitive field (like date of birth) appears in lists:** Verified that `date_of_birth` is strictly absent from `EmployeeListItemResponse`.
- [x] **8 or more tests pass:** Total 14 tests written in `tests/test_employees.py` (19 tests across whole repository), all passing 100%.

---

## 5. Automated Test Results Evidence

```text
============================= test session starts =============================
platform win32 -- Python 3.12.10, pytest-8.3.3, pluggy-1.7.0
plugins: anyio-4.15.1
collected 19 items

tests/test_departments.py::test_departments_returns_list PASSED          [  5%]
tests/test_departments.py::test_departments_count_is_11 PASSED           [ 10%]
tests/test_employees.py::test_get_employees_paginated_default_page_and_size PASSED [ 15%]
tests/test_employees.py::test_get_employees_paginated_custom_slice PASSED [ 21%]
tests/test_employees.py::test_get_employees_privacy_omits_sensitive_date_of_birth PASSED [ 26%]
tests/test_employees.py::test_get_employees_search_by_name PASSED        [ 31%]
tests/test_employees.py::test_get_employees_search_case_insensitivity PASSED [ 36%]
tests/test_employees.py::test_get_employees_department_filter PASSED     [ 42%]
tests/test_employees.py::test_get_single_employee_success_includes_date_of_birth PASSED [ 47%]
tests/test_employees.py::test_get_single_employee_unknown_id_returns_404 PASSED [ 52%]
tests/test_employees.py::test_create_employee_success_returns_201 PASSED [ 57%]
tests/test_employees.py::test_create_employee_bad_email_returns_422 PASSED [ 63%]
tests/test_employees.py::test_patch_employee_updates_fields PASSED       [ 68%]
tests/test_employees.py::test_soft_delete_preserves_row_and_sets_exit_date PASSED [ 73%]
tests/test_employees.py::test_get_manager_team_returns_direct_reports PASSED [ 78%]
tests/test_employees.py::test_get_manager_team_unknown_manager_returns_404 PASSED [ 84%]
tests/test_health.py::test_health_returns_ok PASSED                      [ 89%]
tests/test_seed.py::test_seeder_populates_exact_target_row_counts PASSED [ 94%]
tests/test_seed.py::test_seeder_is_idempotent_when_executed_consecutively PASSED [100%]

======================== 19 passed, 1 warning in 9.44s ========================
```

---

## 6. Official Verification Vault Validation

```text
PASS  Every journal entry balances  -  debits-credits=0.0, unbalanced entries=0
PASS  Payroll equals ledger, every month  -  largest monthly difference=0.00
PASS  Receivables equal open invoices  -  ledger 1100=139,394,278.00, open (sent/overdue/part-paid) invoices=139,394,278.00
PASS  Payroll employees exist  -  payroll rows with unknown employee=0
PASS  Nobody is paid after leaving  -  payroll rows after exit_date=0

5/5 checks passed
```

---

## 7. Git Branches Lineage

* `sriharini/task_4_00` — `EmployeeCreate` schema
* `sriharini/task_4_01` — `EmployeeUpdate` schema
* `sriharini/task_4_02` — `EmployeeResponse` schemas (privacy protection)
* `sriharini/task_4_03` — Pagination on `GET /employees`
* `sriharini/task_4_04` — Case-insensitive keyword search
* `sriharini/task_4_05` — Department filtering
* `sriharini/task_4_06` — Single employee CRUD (`GET`, `POST`, `PATCH`, `DELETE`)
* `sriharini/task_4_07` — Team hierarchy endpoint (`GET /employees/{id}/team`)
* `sriharini/task_4_08` — 14 automated unit tests in `tests/test_employees.py`
* `sriharini/task_4_09` — Task 4 comprehensive report and documentation
