"""Tests for customer input validation helpers."""

from food_order_bot.services.validation import (
    normalize_phone,
    parse_positive_amount,
    parse_positive_piece_count,
)


def test_normalize_phone_accepts_common_formats() -> None:
    """Normalize typical Russian mobile formats to E.164-like output."""

    assert normalize_phone("+7 (999) 123-45-67") == "+79991234567"
    assert normalize_phone("8 999 123 45 67") == "+79991234567"
    assert normalize_phone("9991234567") == "+79991234567"


def test_normalize_phone_rejects_invalid_values() -> None:
    """Reject non-mobile, too short, and empty phone values."""

    assert normalize_phone("") is None
    assert normalize_phone("+74991234567") is None
    assert normalize_phone("12345") is None


def test_parse_positive_amount_valid_and_invalid_cases() -> None:
    """Validate parsing of weighted and piece-based quantity formats."""

    assert parse_positive_amount("1.5 кг") == "1.5 кг"
    assert parse_positive_amount("500 г") == "500 г"
    assert parse_positive_amount("10 шт") == "10 шт"
    assert parse_positive_amount("0 кг") is None
    assert parse_positive_amount("abc") is None


def test_parse_positive_piece_count_valid_and_invalid_cases() -> None:
    """Validate strict whole-piece count parser used for piece goods."""

    assert parse_positive_piece_count("25") == 25
    assert parse_positive_piece_count("25 шт") == 25
    assert parse_positive_piece_count("1.5") is None
    assert parse_positive_piece_count("0") is None
