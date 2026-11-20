# LedgerForge Release Notes — Version 1.0.0 (Production Release)

**Release Version:** `v1.0.0`  
**Release Date:** November 20, 2026  
**Status:** Stable Production Release  
**License:** MIT / Proprietary Enterprise  

---

## 1. Release Overview

LedgerForge `v1.0.0` represents the complete, audited, and hardened enterprise workforce payroll and double-entry accounting engine. Built from foundational principles through 20 engineering milestones, LedgerForge unifies biometric attendance tracking, statutory tax governance, two-step idempotent payroll execution, accounts receivable invoicing, vendor spend management, and real-time financial reporting into an integrated, containerized platform.

The system has undergone full financial reconciliation across 18 historical production months, verifying **7,340 individual payroll records**, **$0.00$ ledger imbalance**, and **zero discrepancy** across all 5 official verification checks.

---

## 2. What is Included in v1.0.0

### 2.1 Double-Entry General Ledger Core
* **Strict Double-Entry Enforcement:** Every posted transaction requires balanced debits and credits ($\sum \text{Debit} - \sum \text{Credit} = 0.00$). Single-sided or unbalanced entries are rejected atomically.
* **Standard Chart of Accounts (COA):** Pre-configured 4-digit chart spanning Assets (`1000-1999`), Liabilities (`2000-2999`), Equity (`3000-3999`), Revenue (`4000-4999`), and Expenses (`5000-5999`).
* **Source-Linked Journal Entries:** Full audit trail linking every journal entry to its originating operational source (`PAYROLL_RUN`, `INVOICE`, `EXPENSE_PAYMENT`).
* **Immutability & Reversals:** Approved journal entries cannot be edited or deleted; erroneous postings must be reversed via compensating journal entries.

### 2.2 Enterprise Payroll Engine & Statutory Governance
* **18 Months Historical Payroll:** 7,340 official employee-month compensation records calculated with $100.00\%$ accuracy within 1 paisa ($< ₹0.01$).
* **Indian Statutory Tax Rules:**
  * **Provident Fund (PF):** $12\%$ employee deduction with statutory basic wage cap ($₹15,000$).
  * **Employee State Insurance (ESI):** $0.75\%$ employee contribution thresholded at gross pay $\le ₹21,000/\text{month}$.
  * **Professional Tax (PT):** State-specific slab calculation (Maharashtra / Karnataka / Tamil Nadu slabs).
  * **Tax Deducted at Source (TDS):** Old and New Tax Regime annual projection engines with standard deduction and tax slabs.
* **Loss of Pay (LOP) & Attendance Pro-Rating:** Dynamic payable days computation based on calendar days, join/exit dates, approved paid leaves, and unexcused absences.
* **Two-Step Idempotent Run Workflow:**
  1. `POST /api/v1/payroll-runs/{month}/process`: Calculates earnings, deductions, and employer cost in `DRAFT` state.
  2. `POST /api/v1/payroll-runs/{month}/approve-and-post`: Transitions run to `APPROVED` and generates balanced general ledger journal entries. Re-running the same month returns the existing run idempotently without duplicate postings.

### 2.3 Attendance & Leave Management
* **Biometric Punch Ingestion:** 150,155 attendance punch records tracked across 745 employees.
* **Missing Checkout Policy:** Configurable handling of missing punch-outs (half-day penalty or standard work shift credit).
* **Leave Balances & Accrual:** Annual privilege, sick, and casual leave ledgers with validation against overdrawing.

### 2.4 Billing, Accounts Receivable & Vendor Expenses
* **Invoicing Workflow:** Draft $\rightarrow$ Sent $\rightarrow$ Partially Paid $\rightarrow$ Paid lifecycle.
* **Automatic Ledger Posting:** Invoicing posts debits to Accounts Receivable (`1100`) and credits to Fee Income (`4001`). Payments debit Cash/Bank (`1001`) and credit Accounts Receivable (`1100`).
* **Vendor Spend & AP:** Expense bill submission, manager approval, duplicate invoice detection (Levenshtein distance & exact bill reference hashing), and Accounts Payable (`2001`) ledger integration.

### 2.5 Real-Time Financial Statements
* **Trial Balance:** Aggregated debit and credit totals across all active accounts with verification that $\sum \text{Debit} = \sum \text{Credit}$.
* **Profit & Loss Statement (Income Statement):** Operating revenue minus operating expenses, calculating net profit before and after tax.
* **Balance Sheet:** Point-in-time statement verifying the fundamental accounting equation:
  $$\text{Assets} = \text{Liabilities} + \text{Equity} + \text{Current Year Retained Earnings}$$

### 2.6 Production Infrastructure & Operations
* **API Versioning:** All operational routes unified under `/api/v1/`.
* **Background Worker Queue:** Long-running 18-month bulk payroll executions run asynchronously (`POST /api/v1/payroll/runs/bulk-18-months-async`) with real-time polling at `/api/v1/jobs/{job_id}/progress`.
* **Containerization:** Production multi-stage `Dockerfile` (with non-root user and secret isolation) and `docker-compose.yml` defining web application, PostgreSQL database, and Redis cache.
* **Structured Observability:** Single-line JSON logging with request IDs, HTTP status, and millisecond duration; active `/health` check performing active database connectivity ping (`SELECT 1`).
* **Automated Backup & Restore:** Atomic database dump and restore script with row-count verification across all 24 tables.
* **Streaming Data Exports:** Memory-efficient generator streaming for CSV downloads and multi-sheet openpyxl Excel workbooks (`/api/v1/exports/employees`, `/api/v1/exports/payroll`, `/api/v1/exports/ledger`), plus incremental delta export (`/api/v1/exports/incremental?since=...`).
* **Comprehensive OpenAPI Documentation:** Interactive Swagger UI (`/docs`) and ReDoc (`/redoc`) with 100% real domain examples across all 52 API endpoints.

---

## 3. What is NOT Included (Deferred to Future Milestones)

To maintain focus on core accounting correctness and audit integrity, the following features are intentionally out of scope for `v1.0.0`:

1. **Direct Banking Clearinghouse Rails (NEFT / RTGS / NACH):**
   * *Status:* The system generates standard bank transfer disbursement CSV files for manual treasury upload. Direct host-to-host API integration with banking partners (e.g., ICICI/HDFC Corporate API) is scheduled for v1.1.0.
2. **Multi-Currency Transactions:**
   * *Status:* All financial entries are processed and stored in Indian Rupees (`INR` / `₹`). Multi-currency ledger revaluation and FX gain/loss adjustments are deferred.
3. **Third-Party Identity Providers (SSO / OAuth2 / SAML):**
   * *Status:* Authentication uses internal PBKDF2/bcrypt-hashed credentials and cryptographically signed JWT tokens with Role-Based Access Control (`ADMIN`, `HR`, `ACCOUNTANT`, `EMPLOYEE`). Google Workspace and Okta SSO integrations are deferred.
4. **Physical Biometric Device Hardware SDKs:**
   * *Status:* The system provides REST endpoints and CSV batch loaders for attendance punches. Direct TCP/IP socket listening to ZKTeco/Hikvision hardware devices is handled by external collectors.

---

## 4. Known Limits & Operational Boundaries

| Operational Dimension | Recommended Boundary | Limit Behavior & Mitigation |
| :--- | :--- | :--- |
| **Synchronous Payroll Batch Size** | Up to **500 employees** per HTTP request | Batches $> 500$ employees should use the asynchronous background job endpoint (`/api/v1/payroll/runs/bulk-18-months-async`) to prevent HTTP gateway timeouts. |
| **Local SQLite vs Production PostgreSQL** | Development only | SQLite serializes database writes via WAL mode. High-concurrency production deployments must use the hosted PostgreSQL container. |
| **Excel Export Memory Ceiling** | Up to **25,000 rows** per Excel download | Datasets $> 25,000$ rows should be exported using `format=csv`, which streams row chunks directly with $O(1)$ memory consumption. |
| **Cache Invalidation Latency** | TTL of **300 seconds (5 mins)** | Financial reports utilize a 5-minute TTL cache. To view immediate ledger postings without waiting for TTL expiration, bypass cache using query parameter `nocache=true`. |

---

## 5. Verification Checklist & Audit Results

* [x] **Check 1: Journal Entry Balance** — Debits equal credits ($\Delta = 0.00$, $0$ unbalanced entries).
* [x] **Check 2: Payroll vs General Ledger** — Largest monthly discrepancy is $₹0.00$.
* [x] **Check 3: Accounts Receivable vs Invoices** — Ledger Account 1100 matches open invoices ($₹139,394,278.00$).
* [x] **Check 4: Payroll Employee Integrity** — 0 payroll rows with unknown employee IDs.
* [x] **Check 5: Leaver Invariance** — 0 payroll rows after recorded exit dates.
* [x] **Check 6: 18-Month Payroll Match** — $7,340 / 7,340$ rows ($100.00\%$) match canonical calculations.
* [x] **Check 7: CI Test Suite** — 37 passed tests, $50\%$ code coverage across all core services.
* [x] **Check 8: Security Audit** — 0 secrets, connection strings, or private keys committed to the repository.

---

## 6. Installation & Quick Start

```bash
# 1. Clone repository
git clone https://github.com/sriharini-dev/ledgerforge.git
cd ledgerforge

# 2. Start container stack (API, PostgreSQL, Redis)
docker compose up -d

# 3. Verify health and documentation
curl http://localhost:8000/health
open http://localhost:8000/docs
```
