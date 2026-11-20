# Changelog

All notable changes to the **LedgerForge Enterprise Platform** will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [1.0.0-rc1] - 2026-11-20

### Added
- **Streaming Data Exports**: High-performance chunked CSV streaming generators for `employees`, `payroll`, and `general ledger` preventing high memory footprints.
- **Excel Export Support**: Multi-column styled Excel (`.xlsx`) generation powered by `openpyxl` with currency number formatting and auto-sized column widths.
- **Incremental Data Synchronization**: Added `GET /api/v1/exports/incremental` with `since` ISO 8601 timestamp parameter to extract delta changes across workforce, payroll, and financial journals.
- **Universal OpenAPI Examples**: Attached concrete, domain-accurate request and response examples to 100% of API endpoints in `/openapi.json`, Swagger UI (`/docs`), and ReDoc (`/redoc`).
- **Comprehensive Mermaid System Architecture**: Added complete component architecture, data pipeline sequence diagrams, and Entity-Relationship models in `docs/ARCHITECTURE.md`.
- **Newcomer-Ready Documentation**: Rebuilt root `README.md` containing a 2-minute quickstart guide, 10 ready-to-run copy-paste cURL examples, and troubleshooting FAQ.
- **Data Integrity Verification Suite**: Automated tests ensuring exact row count and financial sum match between exported files and canonical records ($7,340 \text{ official payroll items}$).

### Changed
- Standardized route definitions with explicit response status codes (`200`, `201`, `401`, `403`, `422`).
- Enhanced query parameter validation with regex pattern matching.

---

## [0.18.0] - 2026-11-19

### Added
- Automated SQLite database backup and point-in-time restore scripts with deep row count validation.
- Structured JSON logging middleware with `X-Request-ID` correlation tracking and microsecond request duration.
- Deep health check endpoint (`/health`) with live SQLite connectivity verification and graceful 503 error handling.
- Locust load-testing harness verifying system performance under concurrent user traffic.
- Pagination for `/api/v1/expenses` and `/api/v1/attendance` tables.
- In-memory TTL caching for heavy financial statements (`Trial Balance`, `P&L`, `Balance Sheet`).

---

## [0.17.0] - 2026-11-17

### Added
- Cloud production deployment configuration for Render (`render.yaml`).
- Dockerfile and multi-stage container optimization for Python 3.12.
- Environment variables hygiene and secret protection guides.

---

## [0.16.0] - 2026-11-17

### Added
- API Versioning under `/api/v1` namespace across all routers.
- Background asynchronous job runner for bulk 18-month payroll calculation.
- Automated progress polling endpoint (`/api/v1/payroll-runs/jobs/{job_id}/progress`).

---

## [0.15.0] - 2026-11-15

### Added
- Core financial reporting engine: Trial Balance, Profit & Loss Statement (P&L), and Balance Sheet.
- Strict double-entry accounting equation validation: $\text{Assets} = \text{Liabilities} + \text{Equity}$.

---

## [0.14.0] - 2026-11-14

### Added
- Statutory compliance schedules for Provident Fund (PF ECR), Employee State Insurance (ESI), and TDS Form 24Q.
- Configurable income tax slabs and parameter management with RBAC controls.

---

## [0.13.0] - 2026-11-13

### Added
- Role-Based Access Control (RBAC) middleware with JWT tokens and Bcrypt password hashing.
- Role matrix enforcement (`ADMIN`, `HR`, `FINANCE`, `EMPLOYEE`).

---

## [0.12.0] - 2026-11-12

### Added
- Idempotent monthly payroll engine across 18 consecutive months.
- Double-entry ledger automated posting with double-click prevention and run reversal mechanism.

---

## [0.11.0] - 2026-11-11

### Added
- Vendor expense voucher lifecycle (Draft $\rightarrow$ Approved $\rightarrow$ Paid).
- Duplicate bill detector using Levenshtein distance and invoice hashing.

---

## [0.10.0] - 2026-11-10

### Added
- Invoicing and receivables subsystem with automatic ledger journal postings.

---

## [0.1.0] - 2026-10-20

### Added
- Initial project scaffolding, SQLAlchemy models, database migrations, and CSV seed pipeline.
