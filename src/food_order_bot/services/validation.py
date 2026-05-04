"""Validation helpers for customer order input."""

from __future__ import annotations

import re

AMOUNT_PATTERN = re.compile(r"^\d+(?:[,.]\d+)?(?:\s*(?:шт|кг|гр|г))?$", re.IGNORECASE)
PIECE_COUNT_PATTERN = re.compile(r"^\d+(?:\s*шт)?$", re.IGNORECASE)


def parse_positive_amount(value: str | None) -> str | None:
    """Parse a positive order amount from user input.

    The bot accepts plain counts like ``25`` and weighted values like
    ``1.5 кг`` because the catalog contains both piece goods and cakes.

    :param value: Raw text received from the customer.
    :type value: str | None
    :returns: Normalized amount text or ``None`` when input is invalid.
    :rtype: str | None
    """

    if value is None:
        return None

    stripped_value = value.strip()
    if AMOUNT_PATTERN.fullmatch(stripped_value) is None:
        return None

    numeric_part = stripped_value.lower()
    for unit in ("шт", "кг", "гр", "г"):
        numeric_part = numeric_part.removesuffix(unit).strip()

    amount = float(numeric_part.replace(",", "."))
    if amount <= 0:
        return None

    return stripped_value


def parse_positive_piece_count(value: str | None) -> int | None:
    """Parse a positive whole-piece count from customer input.

    Used for buuzy categories where the customer must enter a number of
    pieces, not kilograms or grams.

    :param value: Raw text received from the customer.
    :type value: str | None
    :returns: Positive count in pieces or ``None`` when input is invalid.
    :rtype: int | None
    """

    if value is None:
        return None

    stripped_value = value.strip()
    if PIECE_COUNT_PATTERN.fullmatch(stripped_value) is None:
        return None

    numeric_part = stripped_value.lower().removesuffix("шт").strip()
    amount = int(numeric_part)
    if amount <= 0:
        return None

    return amount


def normalize_required_text(value: str | None) -> str | None:
    """Normalize a required free-text field and reject empty values.

    :param value: Raw text received from the customer.
    :type value: str | None
    :returns: Stripped text or ``None`` when the text is empty.
    :rtype: str | None
    """

    if value is None:
        return None

    stripped_value = value.strip()
    if not stripped_value:
        return None

    return stripped_value


def normalize_optional_text(value: str | None) -> str | None:
    """Normalize an optional free-text field.

    :param value: Raw text received from the customer.
    :type value: str | None
    :returns: Stripped text or ``None`` when the text is empty.
    :rtype: str | None
    """

    if value is None:
        return None

    stripped_value = value.strip()
    return stripped_value or None


def normalize_phone(value: str | None) -> str | None:
    """Normalize a Russian mobile phone number.

    The validator accepts common human-entered formats and returns every valid
    mobile number as ``+79XXXXXXXXX``.

    :param value: Raw phone text received from the customer.
    :type value: str | None
    :returns: Normalized phone text or ``None`` when input is invalid.
    :rtype: str | None
    """

    stripped_value = normalize_required_text(value)
    if stripped_value is None:
        return None

    digits = "".join(character for character in stripped_value if character.isdigit())
    if len(digits) == 10 and digits.startswith("9"):
        digits = f"7{digits}"
    elif len(digits) == 11 and digits.startswith("8"):
        digits = f"7{digits[1:]}"

    if len(digits) != 11 or not digits.startswith("79"):
        return None

    return f"+{digits}"
