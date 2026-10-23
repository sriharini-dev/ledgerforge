"""
Salary Service Module for LedgerForge.
Tasks 5_03 & 5_04: Core Salary Calculation, Structure Retrieval, and Revision Engine.

This module provides enterprise-grade, highly readable, and verbose functions
for effective-dated salary structure querying and atomic salary revisions.
"""

from datetime import date, timedelta
from decimal import Decimal
from typing import Any, Dict, List, Optional
from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from app.models.employee import Employee
from app.models.salary_components import SalaryComponent
from app.models.salary_revision import SalaryRevision
from app.models.salary_structure import SalaryStructure


# ==============================================================================
# PHASE 4 (task_5_03): get_structure(employee_id, date)
# ==============================================================================
def get_structure(
    employee_id: str,
    as_of_date: date,
    database_session: Session,
) -> List[SalaryStructure]:
    """
    Retrieves the active salary structure breakdown for an employee on a given calendar date.

    Effective-dating logic:
        A salary structure entry is active on `as_of_date` if:
        effective_from <= as_of_date AND (effective_to IS NULL OR effective_to >= as_of_date)

    Args:
        employee_id: Unique identifier of the employee (e.g. 'EMP-0001').
        as_of_date: Calendar date to query effective compensation for.
        database_session: Active SQLAlchemy database session.

    Returns:
        List of SalaryStructure instances active as of that date.
    """
    sanitized_employee_id: str = employee_id.strip()

    structure_query = (
        select(SalaryStructure)
        .where(
            SalaryStructure.employee_id == sanitized_employee_id,
            SalaryStructure.effective_from <= as_of_date,
            or_(
                SalaryStructure.effective_to.is_(None),
                SalaryStructure.effective_to >= as_of_date,
            ),
        )
        .order_by(SalaryStructure.component_type.asc(), SalaryStructure.component_id.asc())
    )

    active_structures: List[SalaryStructure] = list(
        database_session.scalars(structure_query).all()
    )
    return active_structures


def calculate_structure_summary(
    structures: List[SalaryStructure],
) -> Dict[str, Any]:
    """
    Computes earnings, deductions, and net compensation summary from a list of salary structures.
    """
    total_earnings: Decimal = Decimal("0.00")
    total_deductions: Decimal = Decimal("0.00")
    total_employer_contributions: Decimal = Decimal("0.00")

    components_list: List[Dict[str, Any]] = []

    for item in structures:
        amount: Decimal = Decimal(str(item.monthly_amount))
        comp_type: str = str(item.component_type).upper()

        if comp_type == "EARNING":
            total_earnings += amount
        elif comp_type == "DEDUCTION":
            total_deductions += amount
        elif comp_type == "EMPLOYER_CONTRIBUTION":
            total_employer_contributions += amount

        components_list.append(
            {
                "structure_id": item.structure_id,
                "component_id": item.component_id,
                "component_name": item.component_name,
                "component_type": item.component_type,
                "monthly_amount": amount,
                "effective_from": item.effective_from,
                "effective_to": item.effective_to,
                "revision_id": item.revision_id,
            }
        )

    net_monthly_salary: Decimal = total_earnings - total_deductions
    annual_gross_fixed: Decimal = total_earnings * Decimal("12.00")

    return {
        "monthly_earnings": total_earnings,
        "monthly_deductions": total_deductions,
        "monthly_employer_contributions": total_employer_contributions,
        "monthly_net_take_home": net_monthly_salary,
        "annual_gross_fixed": annual_gross_fixed,
        "components": components_list,
    }


# ==============================================================================
# PHASE 5 (task_5_04): revise_salary(employee_id, new_annual_fixed, ...)
# ==============================================================================
def revise_salary(
    employee_id: str,
    new_annual_fixed: Decimal,
    effective_from: date,
    revision_reason: str,
    database_session: Session,
    approved_by: Optional[str] = None,
    role_id_after: Optional[str] = None,
    custom_component_allocations: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    Executes a salary revision for an employee:
    1. Locates existing active salary structures and closes them (sets effective_to = effective_from - 1 day).
    2. Calculates previous annual fixed and percentage change.
    3. Generates new SalaryRevision record.
    4. Creates new SalaryStructure component entries beginning on `effective_from`.

    Args:
        employee_id: Unique employee ID.
        new_annual_fixed: Revised annual fixed salary total.
        effective_from: Date new salary takes effect.
        revision_reason: Reason string (e.g. 'Annual Increment', 'Promotion').
        database_session: SQLAlchemy session.
        approved_by: Optional approver identifier.
        role_id_after: Optional new role identifier.
        custom_component_allocations: Optional explicit component list with 'component_id' and 'monthly_amount'.
            If not provided, standard default enterprise distribution (Basic 40%, HRA 50% of Basic, etc.) is applied.

    Returns:
        Dict with revision details and newly created salary structures.
    """
    employee = database_session.get(Employee, employee_id)
    if not employee:
        raise ValueError(f"Employee with ID {employee_id} does not exist.")

    # Step 1: Find currently open structure records (effective_to is NULL or >= effective_from)
    open_structures_query = select(SalaryStructure).where(
        SalaryStructure.employee_id == employee_id,
        or_(
            SalaryStructure.effective_to.is_(None),
            SalaryStructure.effective_to >= effective_from,
        ),
    )
    current_open_structures = list(database_session.scalars(open_structures_query).all())

    # Calculate previous annual fixed
    previous_earnings = Decimal("0.00")
    for s in current_open_structures:
        if s.component_type == "EARNING":
            previous_earnings += Decimal(str(s.monthly_amount))
    previous_annual_fixed: Optional[Decimal] = (
        previous_earnings * Decimal("12.00") if previous_earnings > 0 else None
    )

    # Compute percentage change
    pct_change: Optional[Decimal] = None
    if previous_annual_fixed and previous_annual_fixed > 0:
        pct_change = (
            (new_annual_fixed - previous_annual_fixed) / previous_annual_fixed
        ) * Decimal("100.0")
        pct_change = round(pct_change, 2)

    # Close previous active structures by setting effective_to = effective_from - 1 day
    closing_date = effective_from - timedelta(days=1)
    for structure in current_open_structures:
        structure.effective_to = closing_date

    # Step 2: Generate next revision ID
    total_revisions_count = database_session.scalar(select(SalaryRevision.revision_id))
    # Fetch latest revision ID for deterministic prefix
    max_rev_query = (
        select(SalaryRevision.revision_id)
        .order_by(SalaryRevision.revision_id.desc())
        .limit(1)
    )
    latest_revision_id = database_session.scalar(max_rev_query)
    if latest_revision_id and latest_revision_id.startswith("SR-"):
        next_rev_num = int(latest_revision_id.split("-")[1]) + 1
    else:
        next_rev_num = 1
    new_revision_id = f"SR-{next_rev_num:05d}"

    new_revision = SalaryRevision(
        revision_id=new_revision_id,
        employee_id=employee_id,
        effective_from=effective_from,
        revision_reason=revision_reason,
        previous_annual_fixed=previous_annual_fixed,
        new_annual_fixed=new_annual_fixed,
        pct_change=pct_change,
        role_id_after=role_id_after or employee.role_id,
        approved_by=approved_by,
        created_at=date.today(),
    )
    database_session.add(new_revision)
    database_session.flush()

    # Step 3: Determine component distribution
    monthly_gross = new_annual_fixed / Decimal("12.00")
    allocated_components: List[SalaryStructure] = []

    # Query next structure ID counter
    max_struct_query = (
        select(SalaryStructure.structure_id)
        .order_by(SalaryStructure.structure_id.desc())
        .limit(1)
    )
    latest_struct_id = database_session.scalar(max_struct_query)
    if latest_struct_id and latest_struct_id.startswith("SS-"):
        current_struct_counter = int(latest_struct_id.split("-")[1])
    else:
        current_struct_counter = 0

    if custom_component_allocations:
        for alloc in custom_component_allocations:
            current_struct_counter += 1
            struct_id = f"SS-{current_struct_counter:06d}"
            comp_id = alloc["component_id"]
            comp_meta = database_session.get(SalaryComponent, comp_id)
            comp_name = comp_meta.component_name if comp_meta else comp_id
            comp_type = comp_meta.component_type if comp_meta else "EARNING"

            new_struct = SalaryStructure(
                structure_id=struct_id,
                employee_id=employee_id,
                component_id=comp_id,
                component_name=comp_name,
                component_type=comp_type,
                monthly_amount=Decimal(str(alloc["monthly_amount"])),
                effective_from=effective_from,
                effective_to=None,
                revision_id=new_revision_id,
            )
            database_session.add(new_struct)
            allocated_components.append(new_struct)
    else:
        # Standard corporate breakdown:
        # Basic: 40% of monthly gross
        # HRA: 50% of Basic
        # Conveyance: Fixed 1600
        # Medical: Fixed 1250
        # Special Allowance: Balance remainder
        basic_amount = round(monthly_gross * Decimal("0.40"), 2)
        hra_amount = round(basic_amount * Decimal("0.50"), 2)
        conv_amount = Decimal("1600.00")
        med_amount = Decimal("1250.00")
        special_amount = monthly_gross - (basic_amount + hra_amount + conv_amount + med_amount)
        if special_amount < Decimal("0.00"):
            special_amount = Decimal("0.00")

        standard_specs = [
            ("BASIC", "Basic Salary", "EARNING", basic_amount),
            ("HRA", "House Rent Allowance", "EARNING", hra_amount),
            ("CONV", "Conveyance Allowance", "EARNING", conv_amount),
            ("MED", "Medical Allowance", "EARNING", med_amount),
            ("SA", "Special Allowance", "EARNING", special_amount),
        ]

        for cid, cname, ctype, camt in standard_specs:
            current_struct_counter += 1
            struct_id = f"SS-{current_struct_counter:06d}"
            new_struct = SalaryStructure(
                structure_id=struct_id,
                employee_id=employee_id,
                component_id=cid,
                component_name=cname,
                component_type=ctype,
                monthly_amount=camt,
                effective_from=effective_from,
                effective_to=None,
                revision_id=new_revision_id,
            )
            database_session.add(new_struct)
            allocated_components.append(new_struct)

    database_session.flush()

    return {
        "revision_id": new_revision_id,
        "employee_id": employee_id,
        "effective_from": effective_from,
        "previous_annual_fixed": previous_annual_fixed,
        "new_annual_fixed": new_annual_fixed,
        "pct_change": pct_change,
        "closed_structures_count": len(current_open_structures),
        "created_structures_count": len(allocated_components),
    }
