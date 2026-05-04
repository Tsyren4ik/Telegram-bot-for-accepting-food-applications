"""Order draft model and message formatters."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from html import escape
from typing import Literal

from food_order_bot.services.pricing import (
    format_delivery_and_grand_footer_html,
    format_line_total_html,
    format_subtotal_footer_rub,
    line_total_rub,
    order_subtotal_rub,
)

OrderStorageStrategy = Literal["fsm"]

ORDER_STORAGE_STRATEGY: OrderStorageStrategy = "fsm"
REQUIRED_ORDER_FIELDS = (
    "fulfillment_method",
    "address",
    "delivery_time",
    "phone",
    "telegram_id",
    "customer_name",
    "created_at",
)
OPTIONAL_ORDER_FIELDS = ("username", "comment")


@dataclass(slots=True)
class OrderItem:
    """Store one product position inside a multi-item customer order.

    :param category: Selected product category.
    :type category: str
    :param product_variant: Selected product variant inside the category.
    :type product_variant: str
    :param quantity: Ordered item count or weight.
    :type quantity: str
    :param category_slug: Stable category identifier for validation.
    :type category_slug: str | None
    :param variant_slug: Stable variant identifier for validation.
    :type variant_slug: str | None
    """

    category: str
    product_variant: str
    quantity: str
    category_slug: str | None = None
    variant_slug: str | None = None

    def to_fsm_data(self) -> dict[str, str]:
        """Serialize the item into aiogram FSM-compatible data.

        :returns: Dictionary with product item fields.
        :rtype: dict[str, str]
        """

        return {
            "category": self.category,
            "product_variant": self.product_variant,
            "quantity": self.quantity,
            "category_slug": self.category_slug or "",
            "variant_slug": self.variant_slug or "",
        }


@dataclass(slots=True)
class OrderDraft:
    """Store a customer's order while it is being filled in the bot.

    The draft is designed to be serialized into aiogram FSM data during the
    order scenario and formatted before the customer confirms the request.

    :param telegram_id: Telegram user identifier of the customer.
    :type telegram_id: int
    :param customer_name: Display name from the customer's Telegram profile.
    :type customer_name: str
    :param username: Optional Telegram username without the ``@`` prefix.
    :type username: str | None
    :param category: Selected product category.
    :type category: str | None
    :param product_variant: Selected product variant inside the category.
    :type product_variant: str | None
    :param items: Confirmed product positions in the order cart.
    :type items: list[OrderItem]
    :param fulfillment_method: How the customer wants to receive the order.
    :type fulfillment_method: str | None
    :param quantity: Ordered item count or weight, for example ``25`` or
        ``1.5 кг``.
    :type quantity: str | None
    :param address: Delivery address or pickup note.
    :type address: str | None
    :param delivery_time: Desired delivery or pickup time.
    :type delivery_time: str | None
    :param phone: Customer phone number.
    :type phone: str | None
    :param comment: Optional customer comment for the manager.
    :type comment: str | None
    :param created_at: Time when the draft was created.
    :type created_at: datetime
    """

    telegram_id: int
    customer_name: str
    username: str | None = None
    category: str | None = None
    product_variant: str | None = None
    items: list[OrderItem] = field(default_factory=list)
    fulfillment_method: str | None = None
    quantity: str | None = None
    address: str | None = None
    delivery_time: str | None = None
    phone: str | None = None
    comment: str | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def is_complete(self) -> bool:
        """Check whether all fields required for order submission are filled.

        :returns: ``True`` when the draft has every required customer-facing
            field and Telegram service field.
        :rtype: bool
        """

        return bool(self.items) and all(
            getattr(self, field_name) for field_name in REQUIRED_ORDER_FIELDS
        )

    def to_fsm_data(self) -> dict[str, object]:
        """Serialize the order draft into aiogram FSM-compatible data.

        :returns: Dictionary that can be stored in FSM context.
        :rtype: dict[str, object]
        """

        return {
            "telegram_id": self.telegram_id,
            "customer_name": self.customer_name,
            "username": self.username,
            "category": self.category,
            "product_variant": self.product_variant,
            "items": [item.to_fsm_data() for item in self.items],
            "fulfillment_method": self.fulfillment_method,
            "quantity": self.quantity,
            "address": self.address,
            "delivery_time": self.delivery_time,
            "phone": self.phone,
            "comment": self.comment,
            "created_at": self.created_at.isoformat(),
        }


def build_customer_order_preview(order: OrderDraft) -> str:
    """Build the order preview shown to the customer before confirmation.

    :param order: Current order draft.
    :type order: OrderDraft
    :returns: HTML-safe text with all customer-visible order fields.
    :rtype: str
    """

    comment = order.comment or "нет"
    items_text = _format_items(order.items)
    delivery_grand = ""
    if order.items:
        delivery_grand = format_delivery_and_grand_footer_html(
            *order_subtotal_rub(order.items),
            order.fulfillment_method,
            order.address,
        )

    return (
        "✅ <b>Проверьте заказ</b>\n"
        "<i>Если всё верно, подтвердите заявку.</i>\n\n"
        "🧺 <b>Состав заказа:</b>\n"
        f"{items_text}{delivery_grand}\n\n"
        "📦 <b>Детали получения:</b>\n"
        f"🚚 Получение: <b>{_format_optional(order.fulfillment_method)}</b>\n"
        f"📍 Адрес/самовывоз: <b>{_format_optional(order.address)}</b>\n"
        f"🕒 Время: <b>{_format_optional(order.delivery_time)}</b>\n"
        f"📞 Телефон: <b>{_format_optional(order.phone)}</b>\n"
        f"💬 Комментарий: <i>{escape(comment)}</i>"
    )


def build_customer_order_compact_preview(order: OrderDraft) -> str:
    """Build a compact confirmation summary shown after phone input.

    :param order: Current order draft.
    :type order: OrderDraft
    :returns: Short HTML-safe summary with compact cart, delivery, and contact
        fields.
    :rtype: str
    """

    item_count = len(order.items)
    item_word = "позиция" if item_count == 1 else "позиций"
    compact_items = _format_compact_items(order.items)
    pricing_block = ""
    if order.items:
        subtotal, unknown = order_subtotal_rub(order.items)
        pricing_block = (
            format_subtotal_footer_rub(subtotal, unknown)
            + format_delivery_and_grand_footer_html(
                subtotal,
                unknown,
                order.fulfillment_method,
                order.address,
            )
            + "\n\n"
        )
    return (
        "✅ <b>Почти готово</b>\n"
        "<i>Проверьте короткий итог и отправьте заказ.</i>\n\n"
        f"🧺 Товаров: <b>{item_count} {item_word}</b>\n"
        f"{compact_items}\n"
        f"{pricing_block}"
        f"🚚 Получение: <b>{_format_optional(order.fulfillment_method)}</b>\n"
        f"📍 Адрес/самовывоз: <b>{_format_optional(order.address)}</b>\n"
        f"🕒 Время: <b>{_format_optional(order.delivery_time)}</b>\n"
        f"📞 Телефон: <b>{_format_optional(order.phone)}</b>\n\n"
        "👇 Нажмите <b>Отправить</b> или откройте полный просмотр через "
        "<b>Исправить</b>."
    )


def build_manager_order_message(order: OrderDraft) -> str:
    """Build the final manager-facing order message.

    :param order: Completed order draft confirmed by the customer.
    :type order: OrderDraft
    :returns: HTML-safe text containing order and customer Telegram details.
    :rtype: str
    """

    username = f"@{order.username}" if order.username else "не указан"
    comment = order.comment or "нет"
    created_at = order.created_at.astimezone(UTC).strftime("%Y-%m-%d %H:%M UTC")
    items_text = _format_items(order.items)
    delivery_grand = ""
    if order.items:
        delivery_grand = format_delivery_and_grand_footer_html(
            *order_subtotal_rub(order.items),
            order.fulfillment_method,
            order.address,
        )

    return (
        "🔔 <b>НОВЫЙ ЗАКАЗ</b>\n"
        "<i>Клиент подтвердил заявку в боте.</i>\n\n"
        "🧺 <b>Состав заказа:</b>\n"
        f"{items_text}{delivery_grand}\n\n"
        "📦 <b>Получение:</b>\n"
        f"🚚 Способ: <b>{_format_optional(order.fulfillment_method)}</b>\n"
        f"📍 Адрес/самовывоз: <b>{_format_optional(order.address)}</b>\n"
        f"🕒 Время: <b>{_format_optional(order.delivery_time)}</b>\n"
        f"📞 Телефон: <b>{_format_optional(order.phone)}</b>\n"
        f"💬 Комментарий: <i>{escape(comment)}</i>\n\n"
        "👤 <b>Клиент:</b>\n"
        f"🙋 Имя: <b>{escape(order.customer_name)}</b>\n"
        f"🔗 Username: <b>{escape(username)}</b>\n"
        f"🆔 Telegram ID: <code>{order.telegram_id}</code>\n"
        f"🗓 Создан: <code>{created_at}</code>"
    )


def build_cart_preview(items: list[OrderItem]) -> str:
    """Build the customer-facing cart summary.

    :param items: Product positions currently stored in the cart.
    :type items: list[OrderItem]
    :returns: HTML-safe cart text.
    :rtype: str
    """

    return (
        "🧺 <b>В корзине</b>\n\n"
        f"{_format_items(items)}\n\n"
        "👇 <i>Можете добавить ещё товар или перейти к оформлению.</i>"
    )


def _format_items(
    items: list[OrderItem],
    *,
    include_subtotal_footer: bool = True,
) -> str:
    """Format order items as a numbered HTML-safe list with optional totals.

    :param items: Product positions to render.
    :type items: list[OrderItem]
    :param include_subtotal_footer: When ``True``, append priced subtotal
        footer when the cart is not empty.
    :type include_subtotal_footer: bool
    :returns: Numbered item list or an empty-cart placeholder.
    :rtype: str
    """

    if not items:
        return "🛒 <i>Корзина пока пустая.</i>"

    blocks: list[str] = []
    for index, item in enumerate(items, start=1):
        line_total = line_total_rub(
            item.category_slug,
            item.variant_slug,
            item.quantity,
        )
        amount_html = format_line_total_html(line_total)
        blocks.append(
            f"{index}. {_get_item_emoji(item)} <b>{escape(item.category)}</b>\n"
            f"   └ {escape(item.product_variant)}\n"
            f"   └ Количество: <b>{escape(item.quantity)}</b>\n"
            f"   └ Сумма: <b>{amount_html} ₽</b>"
        )

    body = "\n\n".join(blocks)
    if include_subtotal_footer:
        subtotal, unknown = order_subtotal_rub(items)
        body += "\n\n" + format_subtotal_footer_rub(subtotal, unknown)

    return body


def _format_compact_items(items: list[OrderItem]) -> str:
    """Format a short cart summary for compact customer preview.

    Full category and variant names stay in the message body (not in inline
    buttons) so they stay readable on mobile Telegram clients.

    :param items: Product positions to render in compact view.
    :type items: list[OrderItem]
    :returns: Multi-line summary with category, variant, and quantity per item.
    :rtype: str
    """

    if not items:
        return "   └ 🛒 <i>Корзина пока пустая.</i>"

    lines = [
        (
            f"   └ {_get_item_emoji(item)} <b>{escape(item.category)}</b>\n"
            f"      {escape(item.product_variant)} — "
            f"<b>{escape(item.quantity)}</b>"
        )
        for item in items
    ]

    return "\n".join(lines)


def _get_item_emoji(item: OrderItem) -> str:
    """Pick a compact emoji marker for an order item.

    :param item: Product position to classify visually.
    :type item: OrderItem
    :returns: Emoji matching the item's category or product variant.
    :rtype: str
    """

    category = item.category.lower()
    variant = item.product_variant.lower()
    if "готовые буузы" in category:
        return "♨️"
    if "замороженные буузы" in category:
        return "❄️"
    if "торт" in category:
        return "🍰"
    if "пельмени" in variant:
        return "🥟"
    if "блин" in variant:
        return "🥞"
    if "индейк" in variant:
        return "🦃"
    if "котлет" in variant:
        return "🧆"

    return "🍽"


def _format_optional(value: object | None) -> str:
    """Convert an optional order value to HTML-safe display text.

    :param value: Raw field value.
    :type value: object | None
    :returns: Escaped value text or ``не указано`` when the value is empty.
    :rtype: str
    """

    if value is None or value == "":
        return "не указано"

    return escape(str(value))
