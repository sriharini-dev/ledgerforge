
from decimal import Decimal, ROUND_HALF_UP
from typing import Union, Optional


def format_indian_currency(
    amount: Union[Decimal, float, int, str, None],
    include_symbol: bool = True,
    currency_symbol: str = "₹"
) -> str:
    if amount is None or str(amount).strip() == "":
        decimal_amount = Decimal("0.00")
    elif isinstance(amount, Decimal):
        decimal_amount = amount
    else:
        decimal_amount = Decimal(str(amount).strip())

    two_decimal_places = Decimal("0.01")
    rounded_amount = decimal_amount.quantize(two_decimal_places, rounding=ROUND_HALF_UP)

    is_negative = rounded_amount < 0
    absolute_amount = abs(rounded_amount)

    formatted_string = f"{absolute_amount:.2f}"
    integer_part, decimal_part = formatted_string.split(".")

    if len(integer_part) <= 3:
        formatted_integer_part = integer_part
    else:
        hundreds_group = integer_part[-3:]
        
        remaining_higher_digits = integer_part[:-3]
        
        two_digit_groups = []
        while remaining_higher_digits:
            two_digit_groups.insert(0, remaining_higher_digits[-2:])
            remaining_higher_digits = remaining_higher_digits[:-2]
            
        formatted_integer_part = f"{','.join(two_digit_groups)},{hundreds_group}"

    sign_prefix = "-" if is_negative else ""
    formatted_numeric_value = f"{sign_prefix}{formatted_integer_part}.{decimal_part}"

    if include_symbol:
        return f"{currency_symbol} {formatted_numeric_value}"
    
    return formatted_numeric_value
