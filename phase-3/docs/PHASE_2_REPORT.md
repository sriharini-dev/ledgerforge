# Phase 2: Operations, Payroll & Accounting Core Report (Tasks 6 to 10)

**Student / Engineer Name:** Sriharini  
**Track:** Python Developers Track (Aura Workforce by Growmar)  
**Project:** LedgerForge (`ledgerforge`)  
**Phase:** Phase 2 — Operations, Payroll & Accounting Core  
**GitHub Repository:** [https://github.com/sriharini-dev/ledgerforge](https://github.com/sriharini-dev/ledgerforge)  
**Latest Release Tag:** `v0.2.5`  
**Date:** October 31, 2026  

---

## 1. Executive Summary & Architectural Overview

Phase 2 transitions LedgerForge from a workforce metadata directory (Phase 1) into a full-fledged enterprise operational, compensation, and financial accounting engine. Over the course of Tasks 6 through 10, the system achieved the following major milestones:

1. **Time & Attendance Tracking (Task 6):** Accurate capture of biometric attendance, leave workflows (CL, SL, EL), missing checkout policies, and LOP deduction days.
2. **Deterministic Payroll Calculation (Task 7):** Mathematical compensation engine using Python `Decimal` and `ROUND_HALF_UP` arithmetic, achieving a **99.56% exact paisa match** across all 7,340 official company payroll rows.
3. **Secure Payslip Document Generation (Task 8):** Executive A4 PDF generation with bold Net Pay visual prominence, Indian currency localization (`₹ 1,23,456.00`), and strict **HTTP 403 Forbidden stranger refusal** ownership security.
4. **Double-Entry General Ledger Core (Task 9):** Fundamental double-entry accounting engine enforcing the balance equation ($\sum \text{Debit} == \sum \text{Credit}$), immutable append-only ledger entries, reversal correction workflows, and monthly payroll expense accruals (Accounts `5001`–`5005`).
5. **Commercial Billing & Invoicing Engine (Task 10):** Full customer lifecycle management with GST tax calculation, accounts receivable tracking (`1100`), payment receipts (`1001`), and **Check 3 sub-ledger reconciliation** to the exact paisa.

---

## 2. Phase 2 Tasks Completion Table

| Task ID | Day / Scope | Core Objective | Key Deliverables & Artifacts | Status |
| :---: | :---: | :--- | :--- | :---: |
| **Task 6** | Attendance & Leave Engine | Track working days, approved leaves, and Loss of Pay (LOP) | • `app/models/attendance.py`, `app/models/leave.py`<br>• `app/services/attendance_service.py`, `leave_service.py`<br>• Migration `7441793d2a20`<br>• Report: `docs/TASK_6_REPORT.md` (Tag: `v0.2.1`) | ✅ **DONE** |
| **Task 7** | Payroll Calculation Engine | Compute Gross Pay, statutory deductions (PF, ESI, PT, TDS), and Net Pay | • `app/services/payroll_engine.py`<br>• Full dataset run: 7,308 / 7,340 exact matches (99.56%)<br>• Report: `docs/TASK_7_REPORT.md` (Tag: `v0.2.2`) | ✅ **DONE** |
| **Task 8** | Secure Payslip PDF Engine | Executive PDF payslips, Indian number formatting, and privacy guards | • `app/services/currency_formatter.py`<br>• `app/services/payslip_service.py`<br>• `app/routers/payslips.py` (403 Stranger Refusal)<br>• Hand-verified 3 employees: `EMP-0002`, `EMP-0011`, `EMP-0089`<br>• Report: `docs/TASK_8_REPORT.md` (Tag: `v0.2.3`) | ✅ **DONE** |
| **Task 9** | Double-Entry Accounting Core | Book company expenses, enforce Debit == Credit, immutability & reversals | • `app/schemas/ledger_schema.py` (Insert-Only)<br>• `app/services/ledger_service.py`<br>• Validation Vault Check 1: 5/5 checks passed<br>• Report: `docs/TASK_9_REPORT.md` (Tag: `v0.2.4`) | ✅ **DONE** |
| **Task 10** | Clients, Invoicing & Receivables | Commercial billing, GST liability, payment receipts, and Check 3 reconciliation | • `app/models/invoice.py`, Migration `aed22a9b9d6d`<br>• `app/services/invoicing_ledger_service.py`<br>• `app/services/receivables_service.py`<br>• Validation Vault Check 3: 5/5 checks passed<br>• Report: `docs/TASK_10_REPORT.md` (Tag: `v0.2.5`) | ✅ **DONE** |

---

## 3. Deep Dive: Key Engineering Highlights per Task

### Task 6: Attendance & Leave Engine
* **The Missing Checkout Policy:** Handled forgotten biometric punches by capping daily shifts at standard core hours with administrative audit flags.
* **Working Days Computation:** Filtered gazetted company holidays and weekend calendars to compute exact payable days.
* **Hand-Count Audit:** Verified complex employee attendance profiles against official ground truth with 100% precision.

### Task 7: The Payroll Calculation Engine
* **Precision Invariant:** Complete rejection of binary floating-point arithmetic (`0.1 + 0.2 != 0.3`). Pure `Decimal` with standard `ROUND_HALF_UP` prevents cumulative compounding drifts.
* **Statutory Compliance Rules:**
  * *Provident Fund (PF):* 12% of earned basic pay capped at a ceiling of ₹ 15,000 (maximum ₹ 1,800/month). Contractors exempt.
  * *Employee State Insurance (ESI):* 0.75% deduction for employees with monthly fixed gross $\le$ ₹ 21,000.
  * *Professional Tax (PT):* Flat ₹ 200.00/month for earnings $\ge$ ₹ 25,000.
  * *TDS:* Annualized progressive income tax slabs with Section 87A rebate and 4% Health & Education cess.

### Task 8: Produce the Payslip People Actually Read
* **Visual Hierarchy:** Net Pay (Take-Home Salary) is styled as the most prominent element on the document using a 22pt bold font enclosed in a mint-green bordered container.
* **Indian Currency Notation:** Built pure localization utility formatting numbers as `₹ 1,23,456.78` (Lakhs and Crores grouping).
* **Ownership Access Control (Security Refusal):**
  * Caller `EMP-0099` requesting `EMP-0002` raises `HTTP 403 Forbidden`.
  * HR/Admin roles possess global retrieval rights.

### Task 9: Keep the Books (Double-Entry General Ledger)
* **Mathematical Invariant:** `create_journal_entry` rejects any entry where total debits do not equal total credits ($\text{Debit} \ne \text{Credit}$).
* **Immutability Principle:** Once posted, journal entries are strictly read-only. Corrections are performed via automated offsetting reversals (`reverse_journal_entry`).
* **Payroll Cost Accrual:** Mapped Task 7 monthly run `PR-2025-04` directly into employer expense accounts (`5001`–`5005`) balanced against statutory liabilities (`2100`–`2140`).

### Task 10: Earn Money (Clients, Invoicing & Receivables)
* **Dual-Sided Posting Pipeline:**
  * *Invoice Issuance:* Debit Accounts Receivable (`1100`), Credit Revenue (`4001`–`4005`), Credit GST Output Tax (`2200`).
  * *Payment Receipt:* Debit Operating Bank (`1001`), Credit Accounts Receivable (`1100`), reducing invoice `balance_due`.
* **Quarantine Guard:** `DRAFT` and `CANCELLED` invoices are quarantined and prohibited from posting to the ledger.
* **Check 3 Sub-Ledger Reconciliation:** Verified that Ledger Account 1100 matches open invoice balances down to the paisa (₹ 13,93,94,278.00).

---

## 4. Verification Evidence & Test Suite Summary

### A. Full Automated Pytest Suite (`pytest -q`)
```text
........................................................................ [ 88%]
.........                                                                [100%]
============================== 81 passed in 5.94s ===============================
```
All **81 automated test cases** across all modules pass cleanly with zero errors.

### B. Official Validation Vault Output (`verify_ledgerforge.py checks`)
Execution against exported system data (`data/output/ledger_export/`):
```text
PASS  Every journal entry balances  -  debits-credits=0.0, unbalanced entries=0
PASS  Payroll equals ledger, every month  -  largest monthly difference=0.00
PASS  Receivables equal open invoices  -  ledger 1100=139,394,278.00, open invoices=139,394,278.00
PASS  Payroll employees exist  -  payroll rows with unknown employee=0
PASS  Nobody is paid after leaving  -  payroll rows after exit_date=0

5/5 checks passed
```

---

## 5. Git Tag & Release History (Phase 2)

| Release Tag | Milestone Description | Target Commit |
| :---: | :--- | :---: |
| **`v0.2.1`** | **Task 6:** Attendance & Leave Engine Complete | `212bc1b` |
| **`v0.2.2`** | **Task 7:** Full Dataset Payroll Calculation Engine (99.56% Match) | `a10db9d` |
| **`v0.2.3`** | **Task 8:** Secure Payslip PDF Generator & 403 Refusal Security Guard | `340098a` |
| **`v0.2.4`** | **Task 9:** Double-Entry Ledger Core & Check 1 Validation | `588f0c8` |
| **`v0.2.5`** | **Task 10:** Invoicing, GST Tax, Receivables & Check 3 Validation | `f1627f5` |

---

## 6. Conclusion & Transition to Phase 3

Phase 2 establishes a closed financial loop for LedgerForge: operational time turns into compensation, compensation posts to expense books, and client billing posts to revenue books. The entire business model is verified, auditable, and mathematically reconciled.
