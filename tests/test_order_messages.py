"""Tests for order message formatting."""

from datetime import UTC, datetime

from food_order_bot.models.order import (
    OrderDraft,
    OrderItem,
    build_manager_order_message,
)


def test_manager_message_includes_telegram_id_and_escaped_fields() -> None:
    """Ensure manager message keeps Telegram ID and escapes unsafe text."""

    order = OrderDraft(
        telegram_id=123456789,
        customer_name="Иван <b>Тест</b>",
        username="user_name",
        items=[
            OrderItem(
                category="Замороженные буузы",
                product_variant="Классические",
                quantity="25 шт",
                category_slug="frozen-buuzy",
                variant_slug="classic",
            )
        ],
        fulfillment_method="Доставка",
        address="До двери: Москва, ул. Тестовая, 1",
        delivery_time="Сегодня, 14-18",
        phone="+79991234567",
        comment="<script>alert(1)</script>",
        created_at=datetime(2026, 5, 1, 12, 0, tzinfo=UTC),
    )

    message = build_manager_order_message(order)

    assert "Telegram ID" in message
    assert "123456789" in message
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in message
    assert "<script>alert(1)</script>" not in message
