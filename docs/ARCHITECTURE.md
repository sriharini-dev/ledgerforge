# LedgerForge Enterprise Architecture

This document provides the authoritative system architecture, data pipeline workflows, and entity-relationship models for **LedgerForge**. All diagrams are formatted using native Mermaid for real-time visualization on GitHub and compatible markdown renderers.

---

## 1. High-Level Component & Service Architecture

```mermaid
flowchart TD
    subgraph Clients["1. Client & Consumer Layer"]
        Browser["Web Browser & UI Portal\n(/ui, /docs, /redoc)"]
        CLI["Developer CLI & Scripts\n(cURL, Python SDK, Smoke Tests)"]
        Automation["Automated ETL & External ERP\n(Data Exports, Incremental Sync)"]
    end

    subgraph Edge["2. Gateway & Security Middleware"]
        FastAPIApp["FastAPI Application\n(Asynchronous ASGI Kernel)"]
        Logger["Structured JSON Logger\n(X-Request-ID, Latency, LogRecord)"]
        AuthGuard["Security & RBAC Guard\n(JWT Bearer, Roles: ADMIN, HR, EMPLOYEE)"]
        CacheLayer["In-Memory & TTL Cache\n(Report Cache, Invalidation)"]
    end

    subgraph Routers["3. API Routers (/api/v1)"]
        R_Auth["/auth\n(JWT Login & Verification)"]
        R_Emp["/employees\n(Demographics, Salary, Team)"]
        R_Att["/attendance & /leaves\n(Daily Check-ins, PTO, LOP)"]
        R_Exp["/expenses\n(Vendor Bills, Approval, Payments)"]
        R_Pay["/payroll-runs\n(Draft, Calculate, Post, Reverse)"]
        R_Tax["/tax\n(Slabs, Rules, Statutory Rates)"]
        R_Rep["/reports\n(P&L, Balance Sheet, Trial Balance)"]
        R_ExpEngine["/exports\n(Employees, Payroll, Ledger, Incremental)"]
    end

    subgraph CoreServices["4. Business Domain Engines"]
        PayrollEngine["Payroll Calculation Engine\n(Loss of Pay, Fixed CTC, Overtime)"]
        LedgerService["Double-Entry Ledger Service\n(Journal Entries, Balanced Lines: A = L + E)"]
        StatutoryService["Statutory Compliance Engine\n(PF 12%, ESI 0.75%/3.25%, TDS Form 24Q)"]
        ExportEngine["Streaming Export Engine\n(Chunked CSV Generator, OpenPyXL XLSX)"]
        BackupService["Automated Backup & Restore\n(Atomic SQLite VACUUM, Integrity Proof)"]
    end

    subgraph Persistence["5. Persistence & Storage Layer"]
        DB[(Primary Database\nSQLite / PostgreSQL)]
        CSV_Storage[("Canonical Data Storage\n(CSV Files, Data Dictionaries)")]
        Backups[(Timestamped Backups\n/backups/*.db)]
    end

    Clients --> FastAPIApp
    FastAPIApp --> Logger
    Logger --> AuthGuard
    AuthGuard --> CacheLayer
    CacheLayer --> Routers

    R_Auth --> DB
    R_Emp --> DB
    R_Att --> DB
    R_Exp --> LedgerService
    R_Pay --> PayrollEngine
    PayrollEngine --> LedgerService
    R_Tax --> StatutoryService
    R_Rep --> LedgerService
    R_ExpEngine --> ExportEngine

    PayrollEngine --> DB
    LedgerService --> DB
    LedgerService --> CSV_Storage
    ExportEngine --> DB
    ExportEngine --> CSV_Storage
    BackupService --> DB
    BackupService --> Backups
```

---

## 2. High-Performance Streaming Export Pipeline

The export engine supports streaming large enterprise datasets with constant $O(1)$ memory usage:

```mermaid
sequenceDiagram
    autonumber
    actor Client as API Consumer / Stranger
    participant API as FastAPI Router (/exports)
    participant Auth as Security Guard
    participant Engine as Export Service
    participant DB as SQLite / Ledger Store

    Client->>API: GET /api/v1/exports/payroll?format=csv&month=2025-04
    API->>Auth: Validate JWT Bearer & Role ("ADMIN" / "HR")
    Auth-->>API: Authorized
    API->>Engine: fetch_payroll_data(month="2025-04")
    Engine->>DB: Execute query with streaming filters
    DB-->>Engine: Stream cursor rows

    API-->>Client: HTTP 200 OK (Content-Type: text/csv, Transfer-Encoding: chunked)
    loop Chunk by Chunk (250 rows / chunk)
        Engine->>API: Yield CSV String Chunk
        API-->>Client: Stream binary bytes
    end
    Note over Client,DB: Zero memory buffering: handles millions of rows safely.
```

---

## 3. Payroll Lifecycle & Double-Entry Ledger State Machine

Payroll runs transition through deterministic states to ensure idempotency and double-click prevention:

```mermaid
stateDiagram-v2
    [*] --> DRAFT : 1. Initialize Run (/draft)
    DRAFT --> CALCULATED : 2. Process Calculations (/process)
    CALCULATED --> DRAFT : Recalculate / Adjust Inputs
    CALCULATED --> POSTED : 3. Approve & Post to Ledger (/approve-and-post)
    
    state POSTED {
        [*] --> CreateJournalEntry
        CreateJournalEntry --> PostDebitSalariesExpense
        PostDebitSalariesExpense --> PostCreditTDSLiability
        PostCreditTDSLiability --> PostCreditPFLiability
        PostCreditPFLiability --> PostCreditSalariesPayable
        PostCreditSalariesPayable --> ValidateBalance : Debit == Credit
        ValidateBalance --> [*]
    }

    POSTED --> REVERSED : 4. Corrective Reversal (/reverse)
    REVERSED --> [*] : Locked (Immutable Audit Trail)
```

---

## 4. Master Entity-Relationship (ER) Diagram

```mermaid
erDiagram
    DEPARTMENTS ||--o{ EMPLOYEES : "employs"
    ROLES ||--o{ EMPLOYEES : "designates"
    EMPLOYEES ||--o{ EMPLOYEES : "manages"
    EMPLOYEES ||--o{ SALARY_STRUCTURES : "assigned"
    EMPLOYEES ||--o{ ATTENDANCE : "logs"
    EMPLOYEES ||--o{ LEAVE_REQUESTS : "applies"
    EMPLOYEES ||--o{ PAYROLL_ITEMS : "receives"
    
    PAYROLL_RUNS ||--|{ PAYROLL_ITEMS : "contains"
    PAYROLL_RUNS ||--o| JOURNAL_ENTRIES : "posts"
    
    JOURNAL_ENTRIES ||--|{ JOURNAL_LINES : "balances"
    CHART_OF_ACCOUNTS ||--o{ JOURNAL_LINES : "categorizes"
    
    VENDORS ||--o{ EXPENSES : "bills"
    EXPENSES ||--o| JOURNAL_ENTRIES : "generates liability"

    DEPARTMENTS {
        string department_id PK
        string department_name
    }

    EMPLOYEES {
        string employee_id PK
        string full_name
        string work_email UK
        string department_id FK
        string role_id FK
        string manager_id FK
        date hire_date
        date exit_date
        string employment_status
    }

    PAYROLL_RUNS {
        string run_id PK
        date period_start
        date period_end
        decimal total_gross
        decimal total_net
        string status
        string journal_entry_id FK
    }

    PAYROLL_ITEMS {
        string payroll_item_id PK
        string run_id FK
        string employee_id FK
        decimal payable_days
        decimal gross_pay
        decimal pf_employee
        decimal esi_employee
        decimal tds
        decimal total_deductions
        decimal net_pay
    }

    JOURNAL_ENTRIES {
        string entry_id PK
        date entry_date
        string source_type
        string source_id
        string status
        decimal total_debit
        decimal total_credit
    }

    JOURNAL_LINES {
        string line_id PK
        string entry_id FK
        int line_no
        int account_code FK
        decimal debit
        decimal credit
        string line_description
    }

    CHART_OF_ACCOUNTS {
        int account_code PK
        string account_name
        string account_type
    }

    EXPENSES {
        string expense_id PK
        string vendor_id FK
        decimal amount
        string status
        string ledger_entry_id FK
        string payment_ledger_entry_id FK
    }
```
