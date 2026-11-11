# 📋 Day 2 / Task 2 Report: Company Data Model & Migrations

**Project:** LedgerForge  
**Task:** LF-02 — Model the Company: Tables, Relationships and Migrations  
**Branch:** `sriharini/task_2_03`  

---

## 1. Which Columns Can Be Empty and Why? (3-Line Explanation)

1. **`employees.exit_date` and `employees.resignation_date`** can be empty (`NULL`) because actively employed personnel have not resigned or terminated their employment.
2. **`employees.manager_id`** can be empty (`NULL`) because the highest-ranking executive in the organizational hierarchy (e.g., the CEO) has no superior manager to report to.
3. **`employee_assignments.effective_to`** can be empty (`NULL`) because an employee's currently active assignment has no predetermined end date (`NULL` represents "present / ongoing").

---

## 2. Why Does `manager_id` Point to `employees`? (Self-Referencing Foreign Key)

In any enterprise organization, a manager is fundamentally an employee before and during their management responsibilities. 
Creating a separate `managers` table would introduce duplicate fields (name, email, hire date, salary) and violate database normalization principles. 

By having `employees.manager_id` reference `employees.employee_id`, we establish an elegant **self-referencing unary relationship** (1:N) where every manager is stored within the same workforce pool, and the entire corporate reporting hierarchy (org tree) can be traversed recursively.

---

## 3. Think for Yourself: "Who Was in Department D05 on 30 June 2025?"

### The Problem:
Querying `employees.department_id` only returns where employees are assigned *today*, losing historical accuracy when staff transfer or get promoted across departments over time.

### The Solution:
We query the temporal **`employee_assignments`** table using effective date filtering:

```sql
SELECT 
    assignment_id,
    employee_id,
    department_id,
    role_id,
    effective_from,
    effective_to
FROM employee_assignments
WHERE department_id = 'D05'
  AND effective_from <= '2025-06-30'
  AND (effective_to >= '2025-06-30' OR effective_to IS NULL);
```

### Python / SQLAlchemy Query Idea:
```python
from datetime import date
from sqlalchemy import select, and_, or_
from app.models import EmployeeAssignment

target_date = date(2025, 6, 30)

query = (
    select(EmployeeAssignment.employee_id)
    .where(
        EmployeeAssignment.department_id == "D05",
        EmployeeAssignment.effective_from <= target_date,
        or_(
            EmployeeAssignment.effective_to >= target_date,
            EmployeeAssignment.effective_to.is_(None)
        )
    )
)
```

---

## 4. Evidence & Artifacts

| Item | Location in Repository | Status |
|---|---|---|
| **Migration File** | `migrations/versions/23117478efaa_create_organization_and_employee_tables.py` | ✅ Verified & Executed |
| **ER Diagram** | `docs/er_diagram.md` | ✅ Mermaid Diagram Committed |
| **3-Line Explanation** | Section 1 of this document | ✅ Documented |
| **Self-Referencing FK Rationale** | Section 2 of this document | ✅ Documented |

---

## 5. Completion Checklist

- [x] **Migration builds all tables on an empty database:** Verified using `alembic upgrade head` on SQLite.
- [x] **Foreign keys connect the tables correctly:**
  - `roles.department_id` ➡️ `departments.department_id`
  - `employees.department_id` ➡️ `departments.department_id`
  - `employees.role_id` ➡️ `roles.role_id`
  - `employees.manager_id` ➡️ `employees.employee_id` (Self-referencing)
  - `employee_assignments` connected to `employees`, `departments`, `roles`, and `manager_id`.
- [x] **ER diagram is committed:** Saved in `docs/er_diagram.md` with full entity definitions and cardinalities.
- [x] **Separation of Concerns (SoC):** Distinct model files in `app/models/` without verbose comments.
- [x] **Self-documenting code:** Domain methods and semantic properties implemented.
