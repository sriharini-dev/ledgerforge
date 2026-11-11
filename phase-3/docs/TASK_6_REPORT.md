# TASK 6 COMPLETION REPORT: RECORD TIME (ATTENDANCE & LEAVE)

**Project:** LedgerForge (Phase 2)  
**Task:** Task 6 — Record time: attendance and leave (Medium)  
**Author:** Sriharini  
**Branch:** `sriharini/task-6-08-hand-count-verification`  
**Date:** October 2026  
**Status:** **100% COMPLETED (All Completion Criteria Satisfied)**

---

## 1. Executive Summary & Objective

In payroll systems, compensation is calculated directly from active working time and verified presence. Before payroll computation (Task 7) can generate salaries, the system must know:
- Exact days physically present vs. working from home (WFH).
- Loss-of-pay days (unpaid absences and unpaid half-days).
- Approved paid leave consumption deducted against employee quota balances.
- Working-day rules excluding non-billable weekend days (Saturday/Sunday) and declared public holidays.
- Late check-in tracking and overtime accumulation.

---

## 2. Completion Checklist

| Checklist Item | Status | Verification Detail |
|---|:---:|---|
| **Monthly summary equals hand count for 3 employees** | **PASS** | `EMP-0002`, `EMP-0004`, `EMP-0006` matched 100% against manual raw CSV counts for April 2025. |
| **Approving leave reduces the balance correctly** | **PASS** | Auto-deducts from CL/SL/EL, increments used quota, and releases `pending_days` lock. |
| **Weekends and holidays are never counted as leave days** | **PASS** | `calculate_working_days()` strictly filters out Saturdays, Sundays, and declared holidays in `holidays`. |
| **Full loader runs in a reasonable time** | **PASS** | 150,155 attendance records ingested in 16 chunks (~15 seconds) using streaming chunked batch inserts. |
| **Missing checkout rule documented in README** | **PASS** | Official policy rule documented in `README.md`. |
| **Half-day leave architectural sketch** | **PASS** | Documented in `app/services/leave_service.py` architecture header. |
| **Attendance & Leave REST APIs** | **PASS** | FastAPI endpoints mounted at `/employees/{id}/attendance/summary`, `/leaves/apply`, `/leaves/{id}/approve`, `/leaves/{id}/reject`, `/employees/{id}/leave-balance`. |

---

## 3. Evidence: 3-Employee Hand-Count Audit Table (April 2025)

Manual row-by-row counts from `attendance.csv` placed directly beside program output:

| Employee ID | Metric | Hand Count (CSV) | Program Output | Result |
|---|---|:---:|:---:|:---:|
| **EMP-0002** | Days Present (Office) | 2 | 2 | **MATCH [OK]** |
| | Work From Home (WFH) | 18 | 18 | **MATCH [OK]** |
| | Paid Leaves | 0 | 0 | **MATCH [OK]** |
| | Absences (LOP) | 0 | 0 | **MATCH [OK]** |
| | Late Arrivals (`late='Y'`) | 1 | 1 | **MATCH [OK]** |
| | Overtime Hours | 0.0 | 0.0 | **MATCH [OK]** |
| | Missing Checkouts | 0 | 0 | **MATCH [OK]** |
| | Total Effective Days | 20.0 | 20.0 | **MATCH [OK]** |
| **EMP-0004** | Days Present (Office) | 12 | 12 | **MATCH [OK]** |
| | Work From Home (WFH) | 5 | 5 | **MATCH [OK]** |
| | Paid Leaves | 3 | 3 | **MATCH [OK]** |
| | Absences (LOP) | 0 | 0 | **MATCH [OK]** |
| | Late Arrivals (`late='Y'`) | 0 | 0 | **MATCH [OK]** |
| | Overtime Hours | 0.0 | 0.0 | **MATCH [OK]** |
| | Missing Checkouts | 0 | 0 | **MATCH [OK]** |
| | Total Effective Days | 20.0 | 20.0 | **MATCH [OK]** |
| **EMP-0006** | Days Present (Office) | 18 | 18 | **MATCH [OK]** |
| | Work From Home (WFH) | 1 | 1 | **MATCH [OK]** |
| | Paid Leaves | 1 | 1 | **MATCH [OK]** |
| | Absences (LOP) | 0 | 0 | **MATCH [OK]** |
| | Late Arrivals (`late='Y'`) | 1 | 1 | **MATCH [OK]** |
| | Overtime Hours | 0.0 | 0.0 | **MATCH [OK]** |
| | Missing Checkouts | 0 | 0 | **MATCH [OK]** |
| | Total Effective Days | 20.0 | 20.0 | **MATCH [OK]** |

---

## 4. Test Suite Results (47/47 Passing)

```text
tests\test_attendance_and_leave_api.py ...                               [  6%]
tests\test_attendance_service.py .......                                 [ 21%]
tests\test_departments.py ..                                             [ 25%]
tests\test_employees.py ..............                                   [ 55%]
tests\test_hand_count_verification.py ...                                [ 61%]
tests\test_health.py .                                                   [ 63%]
tests\test_leave_service.py .......                                      [ 78%]
tests\test_salary.py ........                                            [ 95%]
tests\test_seed.py ..                                                    [100%]
======================= 47 passed, 10 warnings in 4.96s =======================
```

---

## 5. Architectural Sketch: Half-Day Leave Support

When extending the design to support half-day leaves:
1. **Model Extension:**
   - Add `session_type: Optional[str]` to `LeaveRequest` ('FIRST_HALF', 'SECOND_HALF', or None for full days).
   - In `leave_requests`, field `days` already uses `Numeric(5, 1)`, allowing clean representation of `0.5` days.
   - In `attendance`, status values `HALF_DAY_PAID` or `HALF_DAY_UNPAID` log `hours_worked = 4.0`.
2. **Calculation Logic:**
   - `calculate_working_days(..., half_day=True)` validates the day against weekends/holidays and returns `Decimal("0.5")`.
3. **Quota Deductions:**
   - Balances (CL, SL, EL) smoothly deduct 0.5 increments without requiring schema alterations.
