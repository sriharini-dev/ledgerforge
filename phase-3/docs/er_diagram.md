# LedgerForge — Entity Relationship (ER) Diagram

This document illustrates the data model for LedgerForge's core organizational entities: **Departments**, **Roles**, **Employees**, and **Employee Assignments**.

---

## 🗺️ Entity Relationship Diagram (Mermaid)

```mermaid
erDiagram
    DEPARTMENTS ||--o{ ROLES : "defines (1:N)"
    DEPARTMENTS ||--o{ EMPLOYEES : "employs (1:N)"
    DEPARTMENTS ||--o{ EMPLOYEE_ASSIGNMENTS : "allocated_to (1:N)"
    ROLES ||--o{ EMPLOYEES : "designates (1:N)"
    ROLES ||--o{ EMPLOYEE_ASSIGNMENTS : "specifies (1:N)"
    EMPLOYEES ||--o{ EMPLOYEES : "manages (self-referencing 1:N)"
    EMPLOYEES ||--o{ EMPLOYEE_ASSIGNMENTS : "tracks_history (1:N)"

    DEPARTMENTS {
        string department_id PK "e.g. D00, D01"
        string department_name "Department title"
        string cost_center "Cost center code e.g. CC-100"
        string description "Optional description"
    }

    ROLES {
        string role_id PK "e.g. R001"
        string department_id FK "References departments.department_id"
        string role_title "Role title"
        int level "Job level 1-7"
        string grade "Level classification e.g. L1 Associate"
        decimal band_min_annual "Minimum annual pay (INR)"
        decimal band_mid_annual "Midpoint annual pay (INR)"
        decimal band_max_annual "Maximum annual pay (INR)"
        string overtime_eligible "Y or N"
        int band_year "Year of pay band (e.g. 2026)"
    }

    EMPLOYEES {
        string employee_id PK "e.g. EMP-0001"
        string first_name "First name"
        string last_name "Surname"
        string full_name "Full name"
        string work_email UK "Unique corporate email"
        string gender "Self-declared gender"
        date date_of_birth "Date of birth"
        date hire_date "Date joined"
        date exit_date "Last working day (nullable for active staff)"
        string employment_status "Active, Resigned, Terminated"
        string employment_type "Permanent or Fixed-Term Contract"
        string department_id FK "References departments.department_id"
        string role_id FK "References roles.role_id"
        string manager_id FK "Self-referencing: references employees.employee_id"
        string work_location "City attached to"
        string work_mode "Onsite, Hybrid, Remote"
        string highest_education "Qualification"
        decimal prior_experience_years "Years of experience prior to joining"
        int career_gap_months "Months of career gap"
        decimal commute_distance_km "Commute distance in kilometers"
        string pf_applicable "Y or N (Provident Fund)"
        string esi_applicable "Y or N (Employee State Insurance)"
        int notice_period_days "Notice period in days"
        date resignation_date "Date resignation was submitted (nullable)"
        string exit_type "Voluntary, Involuntary (nullable)"
        string exit_reason "Reason for exit (nullable)"
        date created_at "System record creation timestamp"
    }

    EMPLOYEE_ASSIGNMENTS {
        string assignment_id PK "e.g. AS-00001"
        string employee_id FK "References employees.employee_id"
        date effective_from "Start date of assignment"
        date effective_to "End date (nullable; NULL means currently active)"
        string department_id FK "References departments.department_id"
        string role_id FK "References roles.role_id"
        int job_level "Job level 1-7"
        string manager_id FK "Reporting manager (nullable)"
        string change_reason "Joining, Promotion, Transfer, Manager Change"
    }
```

---

## 📊 Relational Overview

| Parent Table | Child Table | Foreign Key Column | Target Primary Key | Relationship Type | Rationale |
|---|---|---|---|---|---|
| `departments` | `roles` | `roles.department_id` | `departments.department_id` | 1 to Many (1:N) | A department defines multiple job roles. |
| `departments` | `employees` | `employees.department_id` | `departments.department_id` | 1 to Many (1:N) | An employee currently belongs to one department. |
| `roles` | `employees` | `employees.role_id` | `roles.role_id` | 1 to Many (1:N) | An employee holds one current role. |
| `employees` | `employees` | `employees.manager_id` | `employees.employee_id` | 1 to Many (1:N, Self-Ref) | A manager is also an employee. CEO has `manager_id = NULL`. |
| `employees` | `employee_assignments` | `employee_assignments.employee_id` | `employees.employee_id` | 1 to Many (1:N) | Tracks career changes (promotions, transfers) across time. |
| `departments` | `employee_assignments` | `employee_assignments.department_id` | `departments.department_id` | 1 to Many (1:N) | Captures department assignment historical snapshots. |
| `roles` | `employee_assignments` | `employee_assignments.role_id` | `roles.role_id` | 1 to Many (1:N) | Captures historical role title and level changes. |

---

## 🔍 Search Indexes

To ensure ultra-fast querying across 10,000+ employees and assignment history, the following indexes are created:

1. **`ix_roles_department_id`**: Filtering all roles within a department.
2. **`ix_employees_department_id`**: Filtering employees by department.
3. **`ix_employees_role_id`**: Filtering employees by role.
4. **`ix_employees_manager_id`**: Retrieving direct reports / team tree for any manager.
5. **`ix_employees_work_email`**: Fast, unique lookups by email address.
6. **`ix_employee_assignments_employee_id`**: Retrieving the complete career timeline for an employee.
7. **`ix_employee_assignments_department_id`**: Querying departmental headcounts at any point in time.
