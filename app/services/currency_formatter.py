"""
================================================================================
LEDGERFORGE PAYROLL SYSTEM — TASK 8: DOCUMENT & PAYSLIP ENGINE
================================================================================
Module: currency_formatter.py
Author: Sriharini
Description:
    Provides robust, bank-grade currency formatting adhering strictly to the
    Indian Numbering System (Lakhs and Crores grouping).

Rules of Indian Number Formatting:
    1. The lowest three digits (hundreds, tens, units) form the first group
       and are separated by a comma (e.g., 456).
    2. All subsequent digits to the left (thousands, lakhs, crores) are grouped
       in pairs of two (e.g., 12,34,456.00).
    3. Fractional parts (Paisa) are strictly rounded to two decimal places
       using ROUND_HALF_UP arithmetic (no floating-point truncation).
    4. Negative numbers preserve standard unary minus sign (e.g., -₹ 1,234.50).
================================================================================
"""

from decimal import Decimal, ROUND_HALF_UP
from typing import Union, Optional


def format_indian_currency(
    amount: Union[Decimal, float, int, str, None],
    include_symbol: bool = True,
    currency_symbol: str = "₹"
) -> str:
    """
    Format any numeric or string monetary value into the official Indian currency representation.

    Parameters:
    -----------
    amount : Union[Decimal, float, int, str, None]
        The monetary figure to format. Safe against None, floats, strings, and Decimals.
    include_symbol : bool, optional
        Whether to prefix the result with the currency symbol (default: True).
    currency_symbol : str, optional
        The currency symbol to use (default: '₹').

    Returns:
    --------
    str
        Formatted string, e.g., '₹ 1,23,456.78' or '1,23,456.78'.

    Examples:
    ---------
    >>> format_indian_currency(123456.78)
    '₹ 1,23,456.78'
    >>> format_indian_currency("10000000.00")
    '₹ 1,00,00,000.00'
    >>> format_indian_currency(500, include_symbol=False)
    '500.00'
    """
    # --------------------------------------------------------------------------
    # Step 1: Defensive Sanitization & Decimal Conversion
    # --------------------------------------------------------------------------
    if amount is None or str(amount).strip() == "":
        decimal_amount = Decimal("0.00")
    elif isinstance(amount, Decimal):
        decimal_amount = amount
    else:
        # Convert safely from int, float, or numeric string
        decimal_amount = Decimal(str(amount).strip())

    # --------------------------------------------------------------------------
    # Step 2: Commercial Rounding to 2 Decimal Places (Half-Up)
    # --------------------------------------------------------------------------
    two_decimal_places = Decimal("0.01")
    rounded_amount = decimal_amount.quantize(two_decimal_places, rounding=ROUND_HALF_UP)

    # --------------------------------------------------------------------------
    # Step 3: Handle Sign (Positive vs Negative)
    # --------------------------------------------------------------------------
    is_negative = rounded_amount < 0
    absolute_amount = abs(rounded_amount)

    # Split into integer portion and decimal fraction
    formatted_string = f"{absolute_amount:.2f}"
    integer_part, decimal_part = formatted_string.split(".")

    # --------------------------------------------------------------------------
    # Step 4: Indian Grouping Algorithm
    # --------------------------------------------------------------------------
    # If the integer part has 3 or fewer digits, no thousands separator is needed
    if len(integer_part) <= 3:
        formatted_integer_part = integer_part
    else:
        # Take the rightmost 3 digits (Hundreds group)
        hundreds_group = integer_part[-3:]
        
        # Take all remaining digits to the left (Thousands, Lakhs, Crores)
        remaining_higher_digits = integer_part[:-3]
        
        # Group the remaining digits into 2-digit pairs from right to left
        two_digit_groups = []
        while remaining_higher_digits:
            two_digit_groups.insert(0, remaining_higher_digits[-2:])
            remaining_higher_digits = remaining_higher_digits[:-2]
            
        # Join the two-digit groups with commas and append the hundreds group
        formatted_integer_part = f"{','.join(two_digit_groups)},{hundreds_group}"

    # --------------------------------------------------------------------------
    # Step 5: Final Assembly with Optional Prefix Symbol
    # --------------------------------------------------------------------------
    sign_prefix = "-" if is_negative else ""
    formatted_numeric_value = f"{sign_prefix}{formatted_integer_part}.{decimal_part}"

    if include_symbol:
        return f"{currency_symbol} {formatted_numeric_value}"
    
    return formatted_numeric_value
