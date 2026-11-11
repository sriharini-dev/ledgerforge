"""
Tests for Indian Currency Formatter (Task 8: LF-08)
===================================================
"""

from decimal import Decimal
import pytest
from app.services.currency_formatter import format_indian_currency


def test_standard_indian_formatting():
    assert format_indian_currency(Decimal("123456.00")) == "₹ 1,23,456.00"
    assert format_indian_currency(Decimal("123456.78")) == "₹ 1,23,456.78"
    assert format_indian_currency(Decimal("10000000.00")) == "₹ 1,00,00,000.00"


def test_small_amounts():
    assert format_indian_currency(Decimal("0.00")) == "₹ 0.00"
    assert format_indian_currency(Decimal("45.50")) == "₹ 45.50"
    assert format_indian_currency(Decimal("999.00")) == "₹ 999.00"
    assert format_indian_currency(Decimal("1000.00")) == "₹ 1,000.00"


def test_negative_amounts():
    assert format_indian_currency(Decimal("-1234.50")) == "₹ -1,234.50"


def test_rounding_precision():
    # ROUND_HALF_UP rounding check
    assert format_indian_currency(Decimal("123456.785")) == "₹ 1,23,456.79"
    assert format_indian_currency(Decimal("123456.784")) == "₹ 1,23,456.78"


def test_string_and_int_inputs():
    assert format_indian_currency("54321.10") == "₹ 54,321.10"
    assert format_indian_currency(50000) == "₹ 50,000.00"
    assert format_indian_currency(None) == "₹ 0.00"
