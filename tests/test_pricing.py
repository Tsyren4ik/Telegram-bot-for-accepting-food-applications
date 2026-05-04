"""Tests for retail line and subtotal pricing helpers."""

import pytest

from food_order_bot.services.pricing import (
    delivery_charge_estimate_rub,
    format_delivery_and_grand_footer_html,
    format_line_total_html,
    format_subtotal_footer_rub,
    line_total_rub,
    order_subtotal_rub,
)


@pytest.mark.parametrize(
    ("category_slug", "variant_slug", "quantity", "expected"),
    [
        ("frozen-buuzy", "classic", "25 шт", 25 * 105),
        ("frozen-buuzy", "classic", "100 шт", 100 * 100),
        ("hot-buuzy", "beef", "99 шт", 99 * 140),
        ("hot-buuzy", "beef", "100 шт", 100 * 135),
        ("semi-finished", "dumplings", "1 кг", 1500),
        ("semi-finished", "dumplings", "500 г", 750),
        ("semi-finished", "cutlets-beef-pork", "10 шт", 1200),
        ("bird-cherry-cake", "regular", "1.5 кг, 2 шт", 7500),
        ("bird-cherry-cake", "mini", "1 кг, 1 шт", 2700),
    ],
)
def test_line_total_rub_known_catalog_lines(
    category_slug: str,
    variant_slug: str,
    quantity: str,
    expected: int,
) -> None:
    """Priced slugs return stable ruble totals for typical customer strings."""

    assert line_total_rub(category_slug, variant_slug, quantity) == expected


def test_line_total_rub_returns_none_for_bad_or_unknown_input() -> None:
    """Unknown slugs or unparsable quantities yield no automatic price."""

    assert line_total_rub(None, "classic", "10 шт") is None
    assert line_total_rub("frozen-buuzy", None, "10 шт") is None
    assert line_total_rub("frozen-buuzy", "classic", "abc") is None
    assert line_total_rub("unknown-cat", "classic", "10 шт") is None


def test_order_subtotal_rub_counts_unknown_lines() -> None:
    """Subtotal skips unknown lines and reports how many were skipped."""

    class _Line:
        def __init__(
            self,
            category_slug: str | None,
            variant_slug: str | None,
            quantity: str,
        ) -> None:
            self.category_slug = category_slug
            self.variant_slug = variant_slug
            self.quantity = quantity

    items = [
        _Line("frozen-buuzy", "classic", "10 шт"),
        _Line("unknown", "x", "1"),
        _Line("semi-finished", "dumplings", "1 кг"),
    ]
    total, unknown = order_subtotal_rub(items)
    assert unknown == 1
    assert total == 10 * 105 + 1500


def test_format_line_total_html_escapes_none_and_formats_integers() -> None:
    """HTML fragments use thin-space grouping and a dash for unknown."""

    assert format_line_total_html(None) == "—"
    assert "1" in format_line_total_html(1234)


def test_format_subtotal_footer_rub_messages() -> None:
    """Footer copy reflects whether all lines were priced."""

    assert "не удалось" in format_subtotal_footer_rub(0, 2)
    assert "оценка" in format_subtotal_footer_rub(1000, 1)
    assert "1 000" in format_subtotal_footer_rub(1000, 0)


@pytest.mark.parametrize(
    ("fulfillment", "address", "expected"),
    [
        ("Самовывоз", "м. Ясенево", 0),
        ("Доставка", "До двери: Москва", 775),
        ("Доставка", "До метро: м. Тест", 525),
        ("Доставка", "Москва без префикса", None),
        ("", "До двери: x", None),
    ],
)
def test_delivery_charge_estimate_rub(
    fulfillment: str,
    address: str,
    expected: int | None,
) -> None:
    """Delivery estimate follows fulfillment and address prefix rules."""

    assert delivery_charge_estimate_rub(fulfillment, address) == expected


def test_format_delivery_and_grand_footer_html_pickup_and_door() -> None:
    """Grand total includes zero delivery for pickup and midpoint for door."""

    pickup = format_delivery_and_grand_footer_html(
        1000, 0, "Самовывоз", "м. Ясенево"
    )
    assert "0 ₽" in pickup
    assert "1 000" in pickup

    door = format_delivery_and_grand_footer_html(
        1000, 0, "Доставка", "До двери: ул. Ленина 1"
    )
    assert "775" in door
    assert "1 775" in door

    unknown = format_delivery_and_grand_footer_html(
        1000, 0, "Доставка", "ул. Ленина 1"
    )
    assert "не посчитана" in unknown
    assert "по товарам" in unknown


def test_format_delivery_and_grand_footer_html_empty_fulfillment() -> None:
    """No extra block when fulfillment is not chosen yet."""

    assert format_delivery_and_grand_footer_html(500, 0, None, None) == ""
