"""
====================================================================
🐍 LedgerForge — Python Practice Challenges (Task 2 Concepts)
====================================================================
Branch: sriharini/python_practice

How to run this file in your terminal:
    python practice.py
====================================================================
"""

from datetime import date
from decimal import Decimal
from app.models import Department, Role, Employee, EmployeeAssignment


print("=" * 60)
print("🚀 WELCOME TO PYTHON PRACTICE!")
print("=" * 60)

# ------------------------------------------------------------------
# 🎯 CHALLENGE 1: Create an Object & Test Domain Properties
# ------------------------------------------------------------------
# Task:
# 1. Create a `Department` object with:
#    - department_id="D99"
#    - department_name="Artificial Intelligence"
#    - cost_center="CC-999"
#    - description="Building future AI models"
# 2. Print `dept.display_title` and `dept.has_description`.
# ------------------------------------------------------------------

print("\n--- Challenge 1: Department Object ---")
# TODO: Write your code below:




# ------------------------------------------------------------------
# 🎯 CHALLENGE 2: Role Salary Calculations with Decimal
# ------------------------------------------------------------------
# Task:
# 1. Create a `Role` object with:
#    - role_id="R999"
#    - department_id="D99"
#    - role_title="Lead AI Engineer"
#    - level=5
#    - grade="L5 Principal"
#    - band_min_annual=Decimal("2500000.00")
#    - band_mid_annual=Decimal("3500000.00")
#    - band_max_annual=Decimal("4500000.00")
#    - overtime_eligible="N"
# 2. Print `role.formatted_salary_band_range`.
# 3. Print `role.annual_salary_spread_amount`.
# 4. Print `role.is_eligible_for_overtime`.
# ------------------------------------------------------------------

print("\n--- Challenge 2: Role Object & Salary Properties ---")
# TODO: Write your code below:




# ------------------------------------------------------------------
# 🎯 CHALLENGE 3: Employee Logic (Active vs Exited)
# ------------------------------------------------------------------
# Task:
# 1. Create an active employee (exit_date=None, employment_status="Active").
# 2. Check if `emp.is_currently_active_employee` is True.
# 3. Create a resigned employee (exit_date=date(2025, 12, 31), employment_status="Resigned").
# 4. Check if `emp2.is_currently_active_employee` is False.
# ------------------------------------------------------------------

print("\n--- Challenge 3: Employee Active Logic ---")
# TODO: Write your code below:




# ------------------------------------------------------------------
# 🎯 CHALLENGE 4: Write a Python Function for Date Filtering
# ------------------------------------------------------------------
# Task:
# Write a function `is_employee_in_assignment(assignment, check_date)`:
# - It should return True if `assignment.effective_from <= check_date`
#   AND (`assignment.effective_to >= check_date` OR `assignment.effective_to is None`).
# - Otherwise return False.
# ------------------------------------------------------------------

print("\n--- Challenge 4: Date Filter Function ---")


def is_employee_in_assignment(assignment: EmployeeAssignment, check_date: date) -> bool:
    # TODO: Replace the 'pass' below with your code:
    pass


# Test your Challenge 4 function with this sample assignment:
sample_assignment = EmployeeAssignment(
    assignment_id="AS-TEST-1",
    employee_id="EMP-0001",
    department_id="D01",
    role_id="R001",
    job_level=1,
    effective_from=date(2024, 1, 1),
    effective_to=date(2025, 12, 31),
    change_reason="Promotion",
)

test_date_inside = date(2025, 6, 30)
test_date_outside = date(2026, 5, 1)

# print(f"On {test_date_inside}: {is_employee_in_assignment(sample_assignment, test_date_inside)}")  # Should be True
# print(f"On {test_date_outside}: {is_employee_in_assignment(sample_assignment, test_date_outside)}") # Should be False
