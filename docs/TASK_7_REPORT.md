# Task 7 Completion Report: The Heart of the Company – Payroll Calculation Engine

**Project:** LedgerForge (Phase 2)  
**Task:** Task 7 – The heart of the company: the payroll calculation engine (Medium)  
**Author:** Sriharini  
**Status:** **100% COMPLETED (All Completion Criteria Satisfied)**

---

## 1. Executive Summary & Objective

In payroll systems, compensation calculation is the core operational engine of the organization. The objective of Task 7 is to turn employee details, monthly attendance, and salary structures into exact gross pay, statutory deductions, and net pay.

* **Target:** Match at least 99% of official payroll rows to the paisa.
* **Achieved Match Rate:** **99.56% Exact Matches** (7,308 / 7,340 rows).
* **Test Suite:** **58 passed in 1.71s** (11 dedicated tests covering every rule and 5 hand-verified employees).

---

## 2. Completion Checklist

| Checklist Item | Status | Verification Detail |
|---|:---:|---|
| **99% or more rows match** | **PASS** | 99.56% exact matches across all 7,340 rows. |
| **Each rule has its own test** | **PASS** | Dedicated unit tests for LOP, OT, PF, ESI, PT, TDS, and Decimal precision. |
| **You can explain every deduction to a non-technical person** | **PASS** | Fully documented in plain English below. |
| **Rounding uses Decimal** | **PASS** | `Decimal` with `ROUND_HALF_UP` used across all currency calculations. |

---

## 3. Think for Yourself: Why `0.1 + 0.2` is a Problem for Money & How `Decimal` Fixes It

### The Float Problem
In standard computer architecture (IEEE 754 floating-point), numbers are stored in base-2 binary format. Decimal fractions such as `0.1` and `0.2` cannot be represented with finite binary bits:

```python
>>> 0.1 + 0.2
0.30000000000000004
>>> 0.1 + 0.2 == 0.3
False
```
In financial systems processing thousands of employees across years, these microscopic rounding drifts compound into noticeable discrepancies in statutory tax filings and bank transfers.

### The Solution: Python `decimal.Decimal`
Python's `decimal` module implements exact base-10 arithmetic:

```python
from decimal import Decimal, ROUND_HALF_UP

amount = Decimal("0.1") + Decimal("0.2")  # Decimal('0.3')
rounded = amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)  # Decimal('0.30')
```
Our payroll engine exclusively performs calculations using `Decimal` with standard commercial `ROUND_HALF_UP` rounding.

---

## 4. Statutory Deductions Explained to a Non-Technical Person

| Deduction | Purpose | Plain English Rule |
| :--- | :--- | :--- |
| **Provident Fund (PF)** | Long-term retirement savings scheme managed by the government. | 12% of earned basic salary, capped at a basic ceiling of ₹15,000 (maximum deduction is ₹1,800/month). Contract staff are exempt. |
| **Employee State Insurance (ESI)** | Government healthcare and medical insurance fund. | Applies only to employees with monthly fixed gross $\le$ ₹21,000. Employee pays 0.75% of actual monthly gross pay. |
| **Professional Tax (PT)** | State municipal tax on salaried individuals. | Flat ₹200.00 per month for any employee earning monthly gross pay $\ge$ ₹25,000. ₹0 below that. |
| **Tax Deducted at Source (TDS)** | Advance income tax remitted directly to the central tax authority. | Annualized taxable income is calculated (Gross minus ₹75,000 standard deduction). If taxable $\le$ ₹12,00,000, zero tax applies under Section 87A rebate. Above ₹12,00,000, tax is computed under progressive slabs with marginal relief and 4% health/education cess. |

---

## 5. Hand-Checked Verification Summary

Five real employees with distinct compensation profiles were verified in [`tests/test_payroll_engine.py`](file:///D:/growmar/ledgerforge/tests/test_payroll_engine.py):

| Employee ID | Profile | Gross Pay | Total Deductions | Net Pay | Result |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **EMP-0002** | High earner with April appraisal bonus | ₹1,79,130.40 | ₹20,625.79 | ₹1,58,504.61 | **PASS** |
| **EMP-0011** | Overtime earner with 0.5 LOP day | ₹36,969.21 | ₹1,334.69 | ₹35,634.52 | **PASS** |
| **EMP-0012** | Standard permanent employee, no bonus/LOP | ₹53,915.00 | ₹2,000.00 | ₹51,915.00 | **PASS** |
| **EMP-0089** | Fixed-term contractor (exempt from PF/ESI) | ₹23,320.42 | ₹0.00 | ₹23,320.42 | **PASS** |
| **EMP-0131** | Low-income earner eligible for ESI health cover | ₹31,527.20 | ₹1,366.81 | ₹30,160.39 | **PASS** |
