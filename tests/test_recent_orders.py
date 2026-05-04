"""Tests for in-memory recent order/profile storage."""

from datetime import UTC, datetime

from food_order_bot.models.order import OrderDraft, OrderItem
from food_order_bot.services import recent_orders


def test_recent_profile_storage_is_bounded_lru() -> None:
    """Evict the oldest profiles when the LRU limit is exceeded."""

    recent_orders._RECENT_PROFILE_BY_USER_ID.clear()

    limit = recent_orders.MAX_RECENT_USERS
    for user_id in range(1, limit + 2):
        recent_orders.save_recent_profile(
            user_id=user_id,
            address=f"Address {user_id}",
            phone=f"+7999000{user_id:04d}",
        )

    assert len(recent_orders._RECENT_PROFILE_BY_USER_ID) == limit
    assert 1 not in recent_orders._RECENT_PROFILE_BY_USER_ID
    assert (limit + 1) in recent_orders._RECENT_PROFILE_BY_USER_ID


def test_recent_order_snapshot_returns_deepcopy() -> None:
    """Return independent snapshot copy to prevent accidental shared mutation."""

    recent_orders._RECENT_ORDER_BY_USER_ID.clear()
    order = OrderDraft(
        telegram_id=42,
        customer_name="User",
        items=[
            OrderItem(
                category="Тест",
                product_variant="Вариант",
                quantity="10 шт",
            )
        ],
        fulfillment_method="Самовывоз",
        address="м. Ясенево",
        delivery_time="Сегодня, 14-18",
        phone="+79991234567",
        created_at=datetime(2026, 5, 1, 12, 0, tzinfo=UTC),
    )
    recent_orders.save_recent_confirmed_order(order)

    snapshot = recent_orders.get_recent_order_snapshot(42)
    assert snapshot is not None
    snapshot["address"] = "Mutated"

    fresh_snapshot = recent_orders.get_recent_order_snapshot(42)
    assert fresh_snapshot is not None
    assert fresh_snapshot["address"] == "м. Ясенево"
