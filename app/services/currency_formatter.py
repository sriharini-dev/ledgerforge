"""
Indian Currency Formatter Module (Task 8: LF-08)
================================================
Formats monetary values using the Indian numbering system:
Example:
    123456.78   -> "1,23,456.78"
    10000000.00 -> "1,00,00,000.00"
    500.00      -> "500.00"
    -12345.50   -> "-12,345.50"
    0.00        -> "0.00"
"""

from decimal import Decimal, ROUND_HALF_UP
from typing import Union


def format_indian_currency(
    amount: Union[Decimal, float, int, str],
    include_symbol: bool = True,
    symbol: str = "₹"
) -> str:
    """
    Formats a given amount into Indian currency format with comma separation
    for hundreds, thousands, lakhs, and crores.

    Rule:
    - The last three digits (hundreds) are separated by a comma.
    - Subsequent digits to the left are separated in groups of two (lakhs, crores).
    - Decimal part is rounded to exactly two decimal places (ROUND_HALF_UP).
    """
    if amount is None:
        amount = Decimal("0.00")
    elif not isinstance(amount, Decimal):
        amount = Decimal(str(amount))

    # Round to exactly 2 decimal places
    amount = amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    # Check for negative amounts
    is_negative = amount < 0
    abs_amount = abs(amount)

    # Split integer and decimal parts
    parts = f"{abs_amount:.2f}".split(".")
    integer_part = parts[0]
    decimal_part = parts[1]

    # Format integer part in Indian numbering style
    if len(integer_part) <= 3:
        formatted_int = integer_part
    else:
        # Last 3 digits (hundreds)
        last_three = integer_part[-3:]
        # Remaining digits before hundreds
        remaining = integer_part[:-3]
        
        # Group remaining digits by 2 from right to left
        groups = []
        while remaining:
            groups.insert(0, remaining[-2:])
            remaining = remaining[:-2]
            
        formatted_int = ",".join(groups) + "," + last_three

    formatted_number = f"{'-' if is_negative else ''}{formatted_int}.{decimal_part}"

    if include_symbol:
        return f"{symbol} {formatted_number}"
    return formatted_number
