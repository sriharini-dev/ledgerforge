<div align="center">

# ⚡ LedgerForge Enterprise Platform
### Workforce Management, Automated Payroll Engine & Double-Entry Accounting Core

[![Python Version](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115.0-009688.svg?logo=fastapi)](https://fastapi.tiangolo.com)
[![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0-red.svg)](https://www.sqlalchemy.org/)
[![OpenAPI](https://img.shields.io/badge/OpenAPI-3.1.0-green.svg?logo=openapi-initiative)](http://localhost:8000/docs)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Status](https://img.shields.io/badge/build-passing-brightgreen.svg)]()

<p align="center">
  <b>LedgerForge</b> is a mission-critical enterprise platform that unifies workforce administration, biometric attendance, tax-compliant payroll processing, and mathematical double-entry general ledger accounting into a single, high-performance API.
</p>

[Explore Docs](#interactive-api-documentation) •
[1-Minute Quickstart](#quickstart-for-beginners) •
[10 Copy-Paste Examples](#10-ready-to-run-copy-paste-examples) •
[Architecture Blueprint](docs/ARCHITECTURE.md) •
[Changelog](CHANGELOG.md)

</div>

---

## 📋 Table of Contents
1. [About The Project](#about-the-project)
2. [Quickstart for Beginners](#quickstart-for-beginners)
3. [10 Ready-to-Run Copy-Paste Examples](#10-ready-to-run-copy-paste-examples)
4. [Interactive API Documentation](#interactive-api-documentation)
5. [Data Exports & Streaming Architecture](#data-exports--streaming-architecture)
6. [System Architecture Diagram](#system-architecture-diagram)
7. [Running Tests & Verification](#running-tests--verification)
8. [Troubleshooting & FAQ](#troubleshooting--faq)
9. [Release Notes & Changelog](#release-notes--changelog)

---

## 🌟 About The Project

Organizations frequently struggle with disconnected HR portals and accounting systems, causing data drift, inaccurate payroll disbursements, and unbalanced financial ledgers. **LedgerForge** solves this natively:

- **Workforce Lifecycle Management**: Full employee directory, compensation revisions, department hierarchy, and soft-delete safeguards.
- **Biometric Time & Attendance**: Check-in/out logs, missing checkout auto-reconciliation, leave balance tracking, and pro-rated loss-of-pay (LOP).
- **Automated Payroll Engine**: Idempotent monthly calculations across 18 consecutive months (7,340 official items), statutory deductions (PF, ESI, Professional Tax, TDS Form 24Q).
- **Double-Entry General Ledger**: Immutable, balanced journal entries ensuring $\text{Assets} = \text{Liabilities} + \text{Equity}$ with automated run reversals.
- **Memory-Efficient Streaming Exports**: Low-footprint chunked CSV streaming and openpyxl-formatted multi-sheet Excel exports.
- **Incremental Data Sync**: Delta export endpoint (`since=ISO_TIMESTAMP`) returning changes across employees, payroll, and the ledger.

---

## 🚀 Quickstart for Beginners

Follow these steps to get a local instance running in under 2 minutes:

### 1. Prerequisites
- **Python**: Version `3.10`, `3.11`, or `3.12` installed.
- **Git**: Installed and available in your terminal.

### 2. Clone and Setup Environment

```bash
# Clone the repository
git clone https://github.com/sriharini-dev/ledgerforge.git
cd ledgerforge

# Create a virtual environment
python -m venv venv

# Activate the virtual environment
# On Windows (PowerShell):
.\venv\Scripts\Activate.ps1
# On macOS / Linux:
source venv/bin/activate

# Install required dependencies
pip install -r phase-4/requirements.txt
```

### 3. Configure Environment Variables

Create a `.env` file in the project root (or inside `phase-4/`):

```bash
# Copy example configuration
cp phase-4/.env.example phase-4/.env
```

Default content of `phase-4/.env`:
```ini
APP_NAME=LedgerForge
API_V1_STR=/api/v1
SECRET_KEY=ledgerforge-enterprise-secret-key-change-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440
DATABASE_URL=sqlite:///ledgerforge.db
LOG_LEVEL=INFO
```

### 4. Start the Application Server

Run the server from the `phase-4` directory:

```bash
cd phase-4
uvicorn app.main:app --reload --port 8000
```

The API will start immediately at `http://localhost:8000`.

---

## 💡 10 Ready-to-Run Copy-Paste Examples

Open a new terminal while the server is running. You can copy and paste any of these commands directly:

### 1. Health Check & Diagnostics
Verify that the service is operational and the database connection is live.

```bash
curl -X GET "http://localhost:8000/health"
```
**Expected Response:**
```json
{
  "status": "ok",
  "health": "healthy",
  "database": "connected",
  "version": "1.0.0-rc1"
}
```

---

### 2. Authenticate & Obtain JWT Token
Authenticate as an Administrator to retrieve a Bearer access token:

```bash
curl -X POST "http://localhost:8000/api/v1/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"email": "admin@ledgerforge.io", "password": "AdminPassword@123"}'
```
*Save the returned `access_token` into a variable `TOKEN`:*
```bash
# On Linux / macOS:
export TOKEN="<PASTE_ACCESS_TOKEN_HERE>"

# On Windows PowerShell:
$TOKEN="<PASTE_ACCESS_TOKEN_HERE>"
```

---

### 3. List Employees Directory (Paginated)
Fetch employee master records filtered by department:

```bash
curl -X GET "http://localhost:8000/api/v1/employees?page=1&size=5&department_id=D01" \
  -H "Authorization: Bearer $TOKEN"
```

---

### 4. Onboard a New Employee
Create a new permanent employee profile:

```bash
curl -X POST "http://localhost:8000/api/v1/employees" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "first_name": "Priya",
    "last_name": "Nair",
    "work_email": "priya.nair@ledgerforge.io",
    "gender": "Female",
    "date_of_birth": "1994-08-15",
    "hire_date": "2025-01-15",
    "employment_status": "Active",
    "employment_type": "Permanent",
    "department_id": "D01",
    "role_id": "R01",
    "work_location": "Bengaluru",
    "work_mode": "Hybrid",
    "pf_applicable": "Y",
    "esi_applicable": "N"
  }'
```

---

### 5. Submit a Vendor Expense Bill
Submit an operational vendor invoice for managerial approval:

```bash
curl -X POST "http://localhost:8000/api/v1/expenses/submit" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "vendor_id": "V-001",
    "expense_date": "2025-04-01",
    "due_date": "2025-04-15",
    "bill_reference": "BILL-2025-04-AWS",
    "category_account": 5101,
    "amount_excl_gst": 125000.00,
    "gst_rate_percent": 18.00,
    "submitted_by": "EMP-0001",
    "department_id": "D01",
    "description": "Monthly AWS Cloud Production Hosting"
  }'
```

---

### 6. Process Monthly Payroll Engine
Trigger monthly salary and deductions computation for a target payroll month:

```bash
curl -X POST "http://localhost:8000/api/v1/payroll-runs/2025-04/process" \
  -H "Authorization: Bearer $TOKEN"
```

---

### 7. Approve & Post Payroll to General Ledger (Idempotent)
Lock the payroll month and post a balanced double-entry journal entry:

```bash
curl -X POST "http://localhost:8000/api/v1/payroll-runs/2025-04/approve-and-post" \
  -H "Authorization: Bearer $TOKEN"
```

---

### 8. Stream Official Payroll Records as CSV
Stream official calculated payroll rows directly into a file:

```bash
curl -X GET "http://localhost:8000/api/v1/exports/payroll?format=csv&month=2025-04" \
  -H "Authorization: Bearer $TOKEN" \
  -o payroll_april_2025.csv
```

---

### 9. Export General Ledger as Styled Excel (.xlsx)
Download balanced double-entry journal entries and lines as a formatted Excel workbook:

```bash
curl -X GET "http://localhost:8000/api/v1/exports/ledger?format=xlsx&account_code=1100" \
  -H "Authorization: Bearer $TOKEN" \
  -o ledger_account_1100.xlsx
```

---

### 10. Incremental Delta Synchronization
Retrieve changes across employees, payroll, and ledger modified or created since a timestamp:

```bash
curl -X GET "http://localhost:8000/api/v1/exports/incremental?since=2025-01-01T00:00:00Z&resource=all&format=json" \
  -H "Authorization: Bearer $TOKEN"
```

---

## 📖 Interactive API Documentation

LedgerForge auto-generates comprehensive OpenAPI documentation with **real-world production examples** on every single route:

- **Swagger UI**: [http://localhost:8000/docs](http://localhost:8000/docs) (Interactive testing & try-it-out console)
- **ReDoc**: [http://localhost:8000/redoc](http://localhost:8000/redoc) (Clean, structured reference guide)
- **OpenAPI JSON**: [http://localhost:8000/openapi.json](http://localhost:8000/openapi.json)

---

## 📊 System Architecture Diagram

```mermaid
flowchart TD
    Client["Clients & Integrations\n(Browser / cURL / Scripts)"]
    Gateway["FastAPI Kernel\n(JSON Logging + JWT Auth Guard)"]
    
    subgraph Services["Core Engines"]
        Workforce["Employee Service"]
        Payroll["Payroll Engine (18 Months)"]
        Ledger["Double-Entry Ledger Engine"]
        Export["Streaming Export Engine"]
    end
    
    Database[("SQLite Database\nledgerforge.db")]
    
    Client --> Gateway
    Gateway --> Workforce
    Gateway --> Payroll
    Gateway --> Ledger
    Gateway --> Export
    
    Workforce --> Database
    Payroll --> Database
    Ledger --> Database
    Export --> Database
```

*For complete architecture models, sequence flows, and the full Entity-Relationship diagram, see [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).*

---

## 🧪 Running Tests & Verification

The test suite validates data integrity, streaming performance, and RBAC security.

The tests read and write a real database, so prepare one first (once, from `phase-4/`):

```bash
cd phase-4
alembic upgrade head                          # create all tables
python scripts/seed.py                        # employees, salaries, attendance, leave, clients, invoices
python scripts/seed_users.py                  # demo logins (Admin, HR, Employee)
python scripts/seed_tax_rules.py              # tax slabs and statutory rates
python scripts/load_expense_data.py           # vendors and expense bills
python scripts/process_all_18_months_payroll.py   # 18 approved payroll runs (7,340 payroll items)
```

```bash
# Run all tests (from phase-4/) — expected: 207 passed
python -m pytest tests -q

# Run export streaming and official payroll row equality verification
pytest phase-4/tests/test_exports_phase1.py phase-4/tests/test_incremental_and_verification.py -v

# Run OpenAPI real example coverage test
pytest phase-4/tests/test_openapi_examples.py -v
```

### Official Row Equality Guarantee
$$\text{Official Rows in } \texttt{payroll\_calculated.csv} = \text{Database Items} = \text{Streamed CSV Rows} = \mathbf{7,340}$$

---

## ❓ Troubleshooting & FAQ

#### 1. `401 Unauthorized` on API requests
- **Cause**: Missing or expired Bearer token.
- **Fix**: Request a fresh token using `POST /api/v1/auth/login` and include `Authorization: Bearer <TOKEN>` in your header.

#### 2. `Address already in use` error when starting Uvicorn
- **Cause**: Another service is using port 8000.
- **Fix**: Start the server on a different port: `uvicorn app.main:app --port 8080`.

#### 3. Database is locked (`sqlite3.OperationalError: database is locked`)
- **Cause**: Concurrency lock during write-heavy tests.
- **Fix**: Ensure WAL mode is active (`PRAGMA journal_mode=WAL;`).

---

## 📝 Release Notes & Changelog

All notable changes and version milestones are documented in [CHANGELOG.md](CHANGELOG.md) according to the [Keep a Changelog](https://keepachangelog.com/) standard.
