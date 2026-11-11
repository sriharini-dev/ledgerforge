# LedgerForge — Salary & Compensation Entity Relationship (ER) Diagram

This document illustrates the data model for LedgerForge's compensation engine: **Salary Components**, **Salary Revisions**, and **Salary Structures**, and how they link with the core **Employees** and **Roles** tables.

---

## 🗺️ Entity Relationship Diagram (Mermaid)

```mermaid
erDiagram
    EMPLOYEES ||--o{ SALARY_REVISIONS : "receives (1:N)"
    EMPLOYEES ||--o{ SALARY_STRUCTURES : "allocated (1:N)"
    ROLES ||--o{ SALARY_REVISIONS : "qualifies (1:N)"
    SALARY_COMPONENTS ||--o{ SALARY_STRUCTURES : "classifies (1:N)"
    SALARY_REVISIONS ||--o{ SALARY_STRUCTURES : "triggers (1:N)"

    EMPLOYEES {
        string employee_id PK "e.g. EMP-0001"
        string full_name "Employee Name"
        string work_email UK "Corporate Email"
        string department_id FK "Department ID"
        string role_id FK "Role ID"
        string employment_status "Active, Resigned, etc."
    }

    ROLES {
        string role_id PK "e.g. R001"
        string role_title "Role Title"
        int level "Job level 1-7"
        decimal band_min_annual "Min pay band"
        decimal band_max_annual "Max pay band"
    }

    SALARY_COMPONENTS {
        string component_id PK "e.g. BASIC, HRA, CONV, MED, SPECIAL"
        string component_name "Component title"
        string component_type "EARNING, DEDUCTION, EMPLOYER_CONTRIBUTION"
        boolean taxable "Whether subject to taxation"
        text calculation_rule "Computation rule/formula"
        boolean is_fixed "True for fixed amount, False for dynamic"
    }

    SALARY_REVISIONS {
        string revision_id PK "e.g. SR-00001"
        string employee_id FK "References employees.employee_id"
        date effective_from "Effective commencement date"
        text revision_reason "Joining, Annual Increment, Promotion"
        numeric previous_annual_fixed "Previous annual pay (INR)"
        numeric new_annual_fixed "New annual fixed pay (INR)"
        numeric pct_change "Percentage adjustment"
        string role_id_after FK "References roles.role_id"
        string approved_by "Manager / Approver ID"
        date created_at "System creation date"
    }

    SALARY_STRUCTURES {
        string structure_id PK "e.g. SS-000001"
        string employee_id FK "References employees.employee_id"
        string component_id FK "References salary_components.component_id"
        string component_name "Component title at allocation"
        string component_type "EARNING, DEDUCTION, EMPLOYER_CONTRIBUTION"
        numeric monthly_amount "Monthly allocated value (INR)"
        date effective_from "Validity start date (inclusive)"
        date effective_to "Validity end date (inclusive, NULL if active)"
        string revision_id FK "References salary_revisions.revision_id"
    }
```

---

## 📊 Relational Overview & Cardinality

| Parent Table | Child Table | Foreign Key Column | Target Primary Key | Relationship | Rationale |
|---|---|---|---|---|---|
| `employees` | `salary_revisions` | `salary_revisions.employee_id` | `employees.employee_id` | 1 to Many (1:N) | An employee receives multiple compensation revisions throughout their tenure. |
| `employees` | `salary_structures` | `salary_structures.employee_id` | `employees.employee_id` | 1 to Many (1:N) | An employee is allocated multiple effective-dated salary components. |
| `roles` | `salary_revisions` | `salary_revisions.role_id_after` | `roles.role_id` | 1 to Many (1:N) | Tracks the resulting designation/role after a promotion-based revision. |
| `salary_components` | `salary_structures` | `salary_structures.component_id` | `salary_components.component_id` | 1 to Many (1:N) | Categorizes structure allocations into standard component line items (e.g., Basic, HRA). |
| `salary_revisions` | `salary_structures` | `salary_structures.revision_id` | `salary_revisions.revision_id` | 1 to Many (1:N) | A revision event creates a batch of component breakdown rows. |

---

## ⏱️ Effective-Dating Architecture

The salary model implements temporal effective-dating using the `[effective_from, effective_to]` interval on `salary_structures`:

1. **Point-in-Time Queries:**  
   To determine compensation on any calendar date $D$:
   ```sql
   SELECT * FROM salary_structures
   WHERE employee_id = :emp_id
     AND effective_from <= :D
     AND (effective_to IS NULL OR effective_to >= :D);
   ```

2. **Atomic Transitions:**  
   When a revision takes effect on date $T$, previous active structures are terminated on $T - 1\text{ day}$, and new structures begin on $T$ with `effective_to = NULL`.

3. **Monetary Precision:**  
   All monetary amounts use `Decimal(12, 2)` (mapped to `Numeric(12, 2)` in SQL) to prevent floating-point rounding errors.
