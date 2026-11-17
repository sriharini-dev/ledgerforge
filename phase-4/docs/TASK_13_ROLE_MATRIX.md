# LedgerForge Role-Based Access Control (RBAC) Matrix

**Task:** Task 13 – Lock the doors: logins, roles, and permissions  
**Project:** LedgerForge Enterprise Security  
**Status:** Implemented & Verified  

---

## 1. Role Descriptions & Hierarchy

| Role | Target Users | Description |
|---|---|---|
| **`ADMIN`** | System & Finance Directors | Full system access: user administration, reversing ledger entries, approving high-value transactions. |
| **`HR`** | People Operations & Payroll Managers | Can process compensation, generate payslips, approve normal operational bills and view workforce records. |
| **`EMPLOYEE`** | All Corporate Staff | Can submit personal expense claims and view **only their own** personal payslip records. |

---

## 2. Master Endpoint Permission Matrix

| HTTP Method | API Endpoint | Description | EMPLOYEE | HR | ADMIN | Access Rule |
|:---:|---|---|:---:|:---:|:---:|---|
| `POST` | `/auth/login` | User authentication & JWT generation | ✅ | ✅ | ✅ | Public login |
| `POST` | `/payroll-runs/{m}/draft` | Initialize monthly payroll draft | ❌ | ✅ | ✅ | HR / Admin only |
| `POST` | `/payroll-runs/{m}/process` | Calculate compensation engine | ❌ | ✅ | ✅ | HR / Admin only |
| `POST` | `/payroll-runs/{m}/approve-and-post` | Post journal entry to General Ledger | ❌ | ✅ | ✅ | HR / Admin only |
| `POST` | `/payroll-runs/{m}/reverse` | Reverse posted payroll run & journal | ❌ | ❌ | ✅ | **Admin ONLY** |
| `GET` | `/payroll-runs/{m}` | View payroll run status and totals | ❌ | ✅ | ✅ | HR / Admin only |
| `GET` | `/payslips/{id}/{m}` | View PDF or JSON payslip | 🔒 Self | ✅ | ✅ | **Self-only for Employee** |
| `POST` | `/expenses/submit` | Submit vendor bill or expense claim | ✅ | ✅ | ✅ | Any active user |
| `POST` | `/expenses/{id}/approve` | Approve vendor bill for posting | ❌ | ✅ | ✅ | HR / Admin only |
| `POST` | `/expenses/{id}/pay` | Disburse bank payment for bill | ❌ | ✅ | ✅ | HR / Admin only |
| `POST` | `/expenses/check-duplicate` | Scan bill for duplicate heuristic | ❌ | ✅ | ✅ | HR / Admin only |
| `GET` | `/expenses/reconciliation` | Reconcile monthly expense totals | ❌ | ✅ | ✅ | HR / Admin only |

---

## 3. Special Security Rules

1. **Self-Only Payslip Isolation:**
   - When an `EMPLOYEE` calls `/payslips/{employee_id}/{month}`, the system verifies:
     `current_user.employee_id == employee_id`
   - If an employee attempts to view another employee's payslip, the request is immediately rejected with **HTTP 403 Forbidden**.

2. **Deactivation Policy ("Think for Yourself"):**
   - If an employee is deactivated (`is_active = False`), their JWT token is rejected on their very next request with **HTTP 401 Unauthorized**.
