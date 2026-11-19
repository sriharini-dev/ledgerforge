# Aura Workforce - LedgerForge Enterprise Platform

A consolidated repository for the **LedgerForge Enterprise Accounting, Workforce, and Payroll System**, developed as part of the 20-day Aura Workforce technical evaluation.

---

## Repository Structure & Version Matrix

As required by the Aura Workforce Technical Review specifications, all project phases are consolidated within this single verified repository:

```text
ledgerforge/
├── README.md               # Main repository documentation & phase architecture
├── phase-1/                # Phase 1: Core Database Schema, Models & Seed Pipeline (v0.1.0)
├── phase-2/                # Phase 2: Attendance, Leave Engine, Payroll & Invoicing (v0.2.6)
├── phase-3/                # Phase 3: Double-Entry Ledger, Taxes, RBAC & Financial Reports (v0.3.5)
└── phase-4/                # Phase 4: Reserved for release (v0.4.0)
```

### Version Mapping Matrix

| Phase | Directory | Semantic Version | Git Tag | Scope & Milestones |
| :--- | :--- | :--- | :--- | :--- |
| **Phase 1** | `phase-1/` | `v0.1.0` | `phase-1` | Core Database Schema, Models & Seed Pipeline (Tasks 1–5) |
| **Phase 2** | `phase-2/` | `v0.2.6` | `phase-2` | Attendance, Leave Engine, Payroll Engine & Invoicing (Tasks 6–10) |
| **Phase 3** | `phase-3/` | `v0.3.5` | `phase-3` | Double-Entry Ledger, Taxes, RBAC & Financial Statements (Tasks 11–15) |
| **Phase 4** | `phase-4/` | `v0.4.0` | `phase-4` | Reserved for upcoming final release (November 11/12) |

---

## Product Evolution: How the Phases Connect

While each `phase-X/` directory is structured as a self-contained, independently runnable and testable milestone snapshot, they collectively form one unified end-to-end enterprise platform:

### 1. Phase 1 (`phase-1/`) — Version `v0.1.0` (Tasks 1–5)
* **Objective:** Establish the foundational PostgreSQL relational schema and data ingestion pipelines.
* **Core Components:**
  * Master tables: `organizations`, `departments`, `roles`, `employees`, `employee_assignments`.
  * Compensation models: `salary_components`, `salary_structures`, `salary_revisions`.
  * Robust, idempotent CSV data cleaning and chunked seeding pipelines.
  * Basic REST endpoints for departments and employees with automated test suites.

### 2. Phase 2 (`phase-2/`) — Version `v0.2.6` (Tasks 6–10)
* **Objective:** Build real-world operational workforce logic on top of Phase 1 foundation.
* **Core Components:**
  * **Time & Attendance Tracking:** Daily biometric punch processing, holiday calendar integration, and leave application/approval workflows.
  * **Missing Checkout Policy:** Business rule resolving missing checkouts (`check_out = NULL`) as standard 8.0 hours present with 0 overtime and manager audit flagging.
  * **Payroll Calculation Engine:** Exact gross, LOP pro-rating, overtime calculations, standard statutory deductions (PF, ESI, PT, TDS), and bold net pay generation.
  * **Payslip Generation:** Automated PDF generation with Indian currency formatting (`₹`) and ownership security guards.
  * **Invoicing & Receivables:** Client billing, invoice generation, payment capture, and accounts receivable reporting.

### 3. Phase 3 (`phase-3/`) — Version `v0.3.5` (Tasks 11–15)
* **Objective:** Expand the operational platform into a complete, compliant double-entry accounting engine.
* **Core Components:**
  * **Spend & Vendor Expenses:** 3-stage bill lifecycle (Draft → Approved → Paid), duplicate bill detection, and separation-of-duty controls.
  * **Double-Entry General Ledger:** Immutable, insert-only journal entries ensuring `SUM(Debit) == SUM(Credit)` with strict balance guards.
  * **Automated Run-Level Ledger Posting:** Monthly payroll posting to General Ledger with double-click idempotency guard and reversal capabilities across 18 consecutive months.
  * **Role-Based Access Control (RBAC):** Bcrypt hashed authentication, JWT token expiry, role hierarchy matrix (`SUPER_ADMIN`, `ACCOUNTANT`, `HR_MANAGER`, `EMPLOYEE`), and self-service payslip isolation.
  * **Statutory Compliance & Reporting:** Configurable tax parameters, tax slabs, monthly PF ECR, ESI return, and TDS Form 24Q reporting.
  * **Core Financial Statements:** Automated generation of **Trial Balance**, **Profit & Loss Statement (P&L)**, and **Balance Sheet** with zero-difference accounting equation validation (`Assets = Liabilities + Equity`).

### 4. Phase 4 (`phase-4/`) — Version `v0.4.0` (Upcoming Final Phase)
* Reserved for Phase 4 deliverables upon release.

---

## Running and Testing the Phases

Each phase folder is an independent, complete project environment with its own dependencies, database migrations, and automated test suite.

### Quickstart (Running Any Phase)

To run or test any specific phase (e.g., `phase-3`):

```bash
# 1. Navigate into the target phase folder
cd phase-3

# 2. Set up the virtual environment (if not already active)
python -m venv venv
# Windows:
.\venv\Scripts\activate
# Mac/Linux:
# source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
# Copy sample configuration:
cp .env.example .env

# 5. Apply database migrations
alembic upgrade head

# 6. Seed sample data
python scripts/seed.py

# 7. Run the automated test suite
pytest -v
```

---

## Running the Automated Test Suite

To verify the test suite across each phase independently:

```powershell
# Phase 1 Test Suite
cd phase-1; pytest tests; cd ..

# Phase 2 Test Suite
cd phase-2; pytest tests; cd ..

# Phase 3 Test Suite (Complete Platform)
cd phase-3; pytest tests; cd ..
```

---

## Production Release (Task 17: Public Cloud Deployment)

LedgerForge is deployed live to the public internet using Railway Cloud Infrastructure and Hosted PostgreSQL:

- **Live Production URL**: [https://ledgerforge-production-11d8b49f.up.railway.app](https://ledgerforge-production-11d8b49f.up.railway.app)
- **Interactive API Documentation (Swagger)**: [https://ledgerforge-production-11d8b49f.up.railway.app/docs](https://ledgerforge-production-11d8b49f.up.railway.app/docs)
- **Web UI Management Portal**: [https://ledgerforge-production-11d8b49f.up.railway.app/ui](https://ledgerforge-production-11d8b49f.up.railway.app/ui)
- **Live Health Probe**: [https://ledgerforge-production-11d8b49f.up.railway.app/health](https://ledgerforge-production-11d8b49f.up.railway.app/health)
- **Comprehensive Release Report**: [TASK_17_REPORT.md](docs/TASK_17_REPORT.md)

### Verification Commands

```bash
python scripts/smoke_test.py https://ledgerforge-production-11d8b49f.up.railway.app
python verify_ledgerforge.py checks
```

---

## Clean Repository Standards Compliance

This repository strictly adheres to Aura Workforce evaluation standards:
* **One Repository:** All work consolidated within the single registered repository link.
* **No Bloat:** `node_modules/`, `venv/`, `.env` secrets, and binary caches are strictly excluded via `.gitignore`.
* **No Nested `.git` folders:** Verified clean directories to prevent empty or submodule-locked folders on GitHub.
* **Atomic Commits:** Each phase preserved with clear milestone commit history.


## Release Candidate Setup: Quick Start Guide

Any new team member or DevOps engineer can run the complete LedgerForge enterprise stack using Docker:

### Prerequisites
- Docker Engine (v24.0 or higher)
- Docker Compose (v2.20 or higher)
- Git

### Step 1: Clone the Repository
```bash
git clone https://github.com/your-org/ledgerforge.git
cd ledgerforge/phase-4
```

### Step 2: Configure Environment Variables
```bash
cp .env.docker.example .env
```

### Step 3: Launch Multi-Container Stack
```bash
docker compose up -d --build
```

### Step 4: Verify System Health
```bash
curl http://localhost:8000/health
```

### Step 5: Run Automated Tests
```bash
docker compose exec api pytest tests/ -v
```

### Services Architecture
- Web API: `http://localhost:8000` (FastAPI with `/api/v1` routes)
- Background Queue: `localhost:6379` (Redis 7 broker)
- Database: SQLite persistent volume mounted at `/app/data/ledgerforge.db`