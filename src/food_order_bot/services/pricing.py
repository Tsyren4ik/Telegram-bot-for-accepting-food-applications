"""Structured retail price estimates for cart and order previews.

Goods totals follow the catalog price list. Delivery uses the same ranges as
``DELIVERY_TERMS`` in ``catalog`` (midpoint estimate when the address prefix
identifies door vs metro delivery).
"""

from __future__ import annotations

import re
from typing import Final

from food_order_bot.services.validation import parse_positive_piece_count

BUUZY_BULK_THRESHOLD: Final[int] = 100

# (category_slug, variant_slug) -> (retail_rub_per_piece, bulk_rub_per_piece)
BUUZY_PIECE_PRICES_RUB: Final[dict[tuple[str, str], tuple[int, int]]] = {
    ("frozen-buuzy", "classic"): (105, 100),
    ("frozen-buuzy", "beef"): (120, 115),
    ("frozen-buuzy", "lamb"): (150, 145),
    ("hot-buuzy", "classic"): (130, 125),
    ("hot-buuzy", "beef"): (140, 135),
    ("hot-buuzy", "lamb"): (170, 165),
}

# Dumplings: price for 500 g pack (750 ₽ per price list).
DUMPLINGS_BASE_PACK_GRAMS: Final[float] = 500.0
DUMPLINGS_BASE_PACK_PRICE_RUB: Final[int] = 750

# Semi-finished piece goods (per piece).
SEMI_PIECE_PRICE_RUB: Final[dict[str, int]] = {
    "cutlets-beef-pork": 120,
    "beef-pancakes": 120,
    "turkey-broccoli-cutlets": 150,
}

CAKE_CATEGORY_SLUG: Final[str] = "bird-cherry-cake"
CAKE_PRICE_PER_100G_RUB: Final[dict[str, int]] = {
    "regular": 250,
    "mini": 270,
}

# Sync with ``FULFILLMENT_METHODS`` / address prefixes in ``scenarios.order``.
_FULFILLMENT_DELIVERY_LABEL: Final[str] = "Доставка"
_FULFILLMENT_PICKUP_LABEL: Final[str] = "Самовывоз"
_ADDRESS_PREFIX_DOOR: Final[str] = "До двери:"
_ADDRESS_PREFIX_METRO: Final[str] = "До метро:"

# Ranges from ``DELIVERY_TERMS`` in ``catalog`` (MKAD door / metro).
_DELIVERY_DOOR_MKAD_MIN_RUB: Final[int] = 600
_DELIVERY_DOOR_MKAD_MAX_RUB: Final[int] = 950
_DELIVERY_METRO_MIN_RUB: Final[int] = 450
_DELIVERY_METRO_MAX_RUB: Final[int] = 600


def line_total_rub(
    category_slug: str | None,
    variant_slug: str | None,
    quantity: str,
) -> int | None:
    """Estimate the line total in whole rubles for one cart position.

    :param category_slug: Catalog category slug stored on the cart item.
    :type category_slug: str | None
    :param variant_slug: Catalog variant slug stored on the cart item.
    :type variant_slug: str | None
    :param quantity: Human-readable quantity text from the order flow.
    :type quantity: str
    :returns: Non-negative total or ``None`` when the line cannot be priced.
    :rtype: int | None
    """

    if not category_slug or not variant_slug:
        return None

    key = (category_slug, variant_slug)
    if key in BUUZY_PIECE_PRICES_RUB:
        return _buuzy_line_total_rub(key, quantity)

    if category_slug == "semi-finished":
        return _semi_finished_line_total_rub(variant_slug, quantity)

    if category_slug == CAKE_CATEGORY_SLUG:
        return _cake_line_total_rub(variant_slug, quantity)

    return None


def order_subtotal_rub(items: list[object]) -> tuple[int, int]:
    """Sum priced lines and count lines that could not be estimated.

    Accepts any objects with ``category_slug``, ``variant_slug``, and
    ``quantity`` attributes (e.g. :class:`OrderItem`).

    :param items: Cart or order lines to price.
    :type items: list[object]
    :returns: Pair of ``(subtotal_rub, unknown_line_count)``.
    :rtype: tuple[int, int]
    """

    total = 0
    unknown = 0
    for item in items:
        category_slug = getattr(item, "category_slug", None)
        variant_slug = getattr(item, "variant_slug", None)
        quantity = str(getattr(item, "quantity", "") or "")
        line = line_total_rub(
            str(category_slug) if category_slug else None,
            str(variant_slug) if variant_slug else None,
            quantity,
        )
        if line is None:
            unknown += 1
            continue

        total += line

    return total, unknown


def format_line_total_html(line_total: int | None) -> str:
    """Format a single line total for HTML Telegram messages.

    :param line_total: Priced amount or ``None`` when unknown.
    :type line_total: int | None
    :returns: HTML fragment with escaped digits or a dash placeholder.
    :rtype: str
    """

    if line_total is None:
        return "—"

    return f"{line_total:,}".replace(",", " ")


def format_subtotal_footer_rub(subtotal: int, unknown_lines: int) -> str:
    """Build the subtotal footer shown under cart or order item lists.

    :param subtotal: Sum of all priced lines in whole rubles.
    :type subtotal: int
    :param unknown_lines: Number of lines that could not be priced.
    :type unknown_lines: int
    :returns: HTML-safe footer text without outer paragraph tags.
    :rtype: str
    """

    if unknown_lines and subtotal <= 0:
        return (
            "💰 <b>Итого по позициям:</b> <i>не удалось посчитать автоматически</i>"
        )

    amount = f"{subtotal:,}".replace(",", " ")
    if unknown_lines:
        return (
            f"💰 <b>Итого (оценка по позициям):</b> <b>{amount} ₽</b>\n"
            "<i>Часть позиций без авторасчёта — см. прайс.</i>"
        )

    return f"💰 <b>Итого по позициям:</b> <b>{amount} ₽</b>"


def delivery_charge_estimate_rub(
    fulfillment_method: str | None,
    address: str | None,
) -> int | None:
    """Estimate delivery charge in whole rubles from fulfillment and address.

    Pickup is ``0``. For delivery, the bot stores ``«До двери:»`` or
    ``«До метро:»`` prefixes on the address; midpoints of the published ranges
    are used as a single-number estimate. If the prefix is missing (e.g. reused
    profile address), returns ``None``.

    :param fulfillment_method: Human-readable method from the order flow.
    :type fulfillment_method: str | None
    :param address: Stored address or pickup note.
    :type address: str | None
    :returns: Non-negative estimate, ``0`` for pickup, or ``None`` when
        delivery cannot be auto-estimated.
    :rtype: int | None
    """

    method = (fulfillment_method or "").strip()
    if not method:
        return None

    if method == _FULFILLMENT_PICKUP_LABEL:
        return 0

    if method != _FULFILLMENT_DELIVERY_LABEL:
        return None

    raw = (address or "").strip()
    if raw.startswith(_ADDRESS_PREFIX_DOOR):
        return (
            _DELIVERY_DOOR_MKAD_MIN_RUB + _DELIVERY_DOOR_MKAD_MAX_RUB
        ) // 2

    if raw.startswith(_ADDRESS_PREFIX_METRO):
        return (_DELIVERY_METRO_MIN_RUB + _DELIVERY_METRO_MAX_RUB) // 2

    return None


def format_delivery_and_grand_footer_html(
    goods_subtotal: int,
    unknown_item_lines: int,
    fulfillment_method: str | None,
    address: str | None,
) -> str:
    """Append delivery line and grand total after the goods subtotal footer.

    Omits output when ``fulfillment_method`` is empty (e.g. cart-only screens).

    :param goods_subtotal: Sum of priced cart lines in rubles.
    :type goods_subtotal: int
    :param unknown_item_lines: Count of lines without auto price.
    :type unknown_item_lines: int
    :param fulfillment_method: Human-readable fulfillment from the draft.
    :type fulfillment_method: str | None
    :param address: Delivery address or pickup note.
    :type address: str | None
    :returns: HTML-safe block starting with blank lines, or empty string.
    :rtype: str
    """

    method = (fulfillment_method or "").strip()
    if not method:
        return ""

    charge = delivery_charge_estimate_rub(method, address)
    parts: list[str] = []

    if method == _FULFILLMENT_PICKUP_LABEL:
        parts.append("🚚 <b>Доставка:</b> 0 ₽ <i>(самовывоз)</i>")
        grand = goods_subtotal
    elif method == _FULFILLMENT_DELIVERY_LABEL:
        if charge is not None:
            door_mid = (
                _DELIVERY_DOOR_MKAD_MIN_RUB + _DELIVERY_DOOR_MKAD_MAX_RUB
            ) // 2
            if charge == door_mid:
                parts.append(
                    "🚚 <b>Доставка (ориентир, МКАД до двери):</b> "
                    f"<b>{_format_money_plain(charge)} ₽</b>\n"
                    "<i>Диапазон по прайсу 600–950 ₽; точная сумма у менеджера.</i>"
                )
            else:
                parts.append(
                    "🚚 <b>Доставка (ориентир, до метро):</b> "
                    f"<b>{_format_money_plain(charge)} ₽</b>\n"
                    "<i>Диапазон по прайсу 450–600 ₽; точная сумма у менеджера.</i>"
                )
            grand = goods_subtotal + charge
        else:
            parts.append(
                "🚚 <b>Доставка:</b> <i>не посчитана автоматически</i> "
                "(нужен тип «До двери» или «До метро» в адресе, либо уточнение "
                "у менеджера)."
            )
            grand_note = ""
            if unknown_item_lines:
                grand_note = (
                    "\n<i>Сумма условная: часть товаров без автоцен.</i>"
                )
            parts.append(
                f"💵 <b>Итого по товарам (ориентир):</b> "
                f"<b>{_format_money_plain(goods_subtotal)} ₽</b>{grand_note}"
            )
            return "\n\n" + "\n".join(parts)
    else:
        return ""

    grand_note = ""
    if unknown_item_lines:
        grand_note = (
            "\n<i>Итог условный: часть товаров без автоцен; доставка — оценка."
            "</i>"
        )

    parts.append(
        f"💵 <b>Итого к оплате (ориентир):</b> "
        f"<b>{_format_money_plain(grand)} ₽</b>{grand_note}"
    )

    return "\n\n" + "\n".join(parts)


def _format_money_plain(amount: int) -> str:
    """Format an integer ruble amount with thin spaces as thousands separators.

    :param amount: Non-negative total in rubles.
    :type amount: int
    :returns: Digits with space grouping, no HTML tags.
    :rtype: str
    """

    return f"{amount:,}".replace(",", " ")


def _buuzy_line_total_rub(
    key: tuple[str, str],
    quantity: str,
) -> int | None:
    pieces = parse_positive_piece_count(quantity.strip())
    if pieces is None:
        return None

    retail, bulk = BUUZY_PIECE_PRICES_RUB[key]
    unit = bulk if pieces >= BUUZY_BULK_THRESHOLD else retail
    return pieces * unit


def _semi_finished_line_total_rub(variant_slug: str, quantity: str) -> int | None:
    if variant_slug == "dumplings":
        kg = _parse_kg_from_weight_text(quantity)
        if kg is None or kg <= 0:
            return None

        packs = kg / (DUMPLINGS_BASE_PACK_GRAMS / 1000.0)
        return int(round(packs * DUMPLINGS_BASE_PACK_PRICE_RUB))

    unit = SEMI_PIECE_PRICE_RUB.get(variant_slug)
    if unit is None:
        return None

    pieces = parse_positive_piece_count(quantity.strip())
    if pieces is None:
        return None

    return pieces * unit


def _cake_line_total_rub(variant_slug: str, quantity: str) -> int | None:
    price_per_100g = CAKE_PRICE_PER_100G_RUB.get(variant_slug)
    if price_per_100g is None:
        return None

    parsed = _parse_cake_weight_kg_and_piece_count(quantity)
    if parsed is None:
        return None

    weight_kg, cake_count = parsed
    hundred_gram_units = weight_kg * 10.0 * float(cake_count)
    return int(round(hundred_gram_units * float(price_per_100g)))


def _parse_cake_weight_kg_and_piece_count(quantity: str) -> tuple[float, int] | None:
    parts = [part.strip() for part in quantity.split(",")]
    if len(parts) != 2:
        return None

    weight_kg = _parse_kg_from_weight_text(parts[0])
    cake_count = parse_positive_piece_count(parts[1])
    if weight_kg is None or cake_count is None:
        return None

    return weight_kg, cake_count


def _parse_kg_from_weight_text(raw: str) -> float | None:
    """Parse a positive mass in kilograms from common customer strings.

    :param raw: Fragment like ``1.5 кг``, ``500 г``, or ``1 кг``.
    :type raw: str
    :returns: Mass in kilograms or ``None`` when parsing fails.
    :rtype: float | None
    """

    if not raw:
        return None

    normalized = raw.strip().lower().replace(",", ".")
    normalized = re.sub(r"\s+", "", normalized)

    for suffix in ("кг", "kg"):
        if normalized.endswith(suffix):
            number = normalized[: -len(suffix)]
            try:
                value = float(number)
            except ValueError:
                return None

            return value if value > 0 else None

    for suffix in ("гр", "г", "g"):
        if normalized.endswith(suffix):
            number = normalized[: -len(suffix)]
            try:
                grams = float(number)
            except ValueError:
                return None

            kg = grams / 1000.0
            return kg if kg > 0 else None

    return None
