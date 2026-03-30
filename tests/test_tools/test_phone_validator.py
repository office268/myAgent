"""Tests for Israeli phone normalization."""

import pytest
from batmitzvah_leads.tools.phone_validator import normalize_israeli_phone, is_valid_israeli_phone


@pytest.mark.parametrize("raw,expected", [
    ("054-1234567", "+972541234567"),
    ("054 123 4567", "+972541234567"),
    ("0541234567", "+972541234567"),
    ("+972541234567", "+972541234567"),
    ("972541234567", "+972541234567"),
    ("050-9876543", "+972509876543"),
    ("", None),
    ("invalid", None),
    ("123", None),
])
def test_normalize_phone(raw, expected):
    result = normalize_israeli_phone(raw)
    assert result == expected


def test_valid_phone():
    assert is_valid_israeli_phone("054-1234567") is True


def test_invalid_phone():
    assert is_valid_israeli_phone("abc") is False
    assert is_valid_israeli_phone("") is False
