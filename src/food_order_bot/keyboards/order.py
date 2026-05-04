"""Inline keyboards for the structured order scenario."""

from __future__ import annotations

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

from food_order_bot.config.catalog import PRODUCT_CATALOG, ProductCategory

CATEGORY_CALLBACK_PREFIX = "catalog:category:"
VARIANT_CALLBACK_PREFIX = "catalog:variant:"
FULFILLMENT_CALLBACK_PREFIX = "order:fulfillment:"
DELIVERY_ADDRESS_TYPE_CALLBACK_PREFIX = "order:delivery_type:"
DELIVERY_DATE_CALLBACK_PREFIX = "order:delivery_date:"
DELIVERY_TIME_WINDOW_CALLBACK_PREFIX = "order:delivery_time:"
DELIVERY_SLOT_CALLBACK_PREFIX = "order:delivery_slot:"
PICKUP_POINT_CALLBACK_PREFIX = "order:pickup:"
CAKE_WEIGHT_CALLBACK_PREFIX = "order:cake:weight:"
CAKE_COUNT_CALLBACK_PREFIX = "order:cake:count:"
CAKE_COMBO_CALLBACK_PREFIX = "order:cake:combo:"
BUUZY_COUNT_CALLBACK_PREFIX = "order:buuzy:count:"
SEMI_FINISHED_AMOUNT_CALLBACK_PREFIX = "order:semi:amount:"
BACK_TO_CATEGORIES_CALLBACK = "order:back:categories"
BACK_ORDER_CALLBACK = "order:back"
SKIP_COMMENT_CALLBACK = "order:comment:skip"
CONFIRM_ORDER_CALLBACK = "order:confirm"
EDIT_ORDER_CALLBACK = "order:edit"
CANCEL_ORDER_CALLBACK = "order:cancel"
ADD_MORE_ITEM_CALLBACK = "order:cart:add"
CHECKOUT_ORDER_CALLBACK = "order:cart:checkout"
CLEAR_CART_CALLBACK = "order:cart:clear"
OPEN_CART_CALLBACK = "order:cart:open"
REMOVE_CART_ITEM_CALLBACK_PREFIX = "order:cart:remove:"
EDIT_FIELD_CALLBACK_PREFIX = "order:edit:"
USE_LAST_ADDRESS_CALLBACK = "order:reuse:address"
USE_LAST_PHONE_CALLBACK = "order:reuse:phone"

EDITABLE_FIELDS: tuple[tuple[str, str], ...] = (
    ("fulfillment_method", "Получение"),
    ("address", "Адрес"),
    ("delivery_time", "Время"),
    ("phone", "Телефон"),
    ("comment", "Комментарий"),
)

CATEGORY_BUTTON_LABELS: dict[str, str] = {
    "frozen-buuzy": "❄️ Замороженные буузы",
    "hot-buuzy": "♨️ Готовые буузы",
    "semi-finished": "🥟 Пельмени, котлеты, блины",
    "bird-cherry-cake": "🍰 Черемуховый торт",
}

VARIANT_BUTTON_LABELS: dict[tuple[str, str], str] = {
    ("frozen-buuzy", "classic"): "🥟 Классические (говядина/свинина), 105₽/шт",
    ("frozen-buuzy", "beef"): "🐮 Говядина, 120₽/шт",
    ("frozen-buuzy", "lamb"): "🐏 Баранина, 150₽/шт",
    ("hot-buuzy", "classic"): "🥟 Классические (говядина/свинина), 130₽/шт",
    ("hot-buuzy", "beef"): "🐮 Говядина, 140₽/шт",
    ("hot-buuzy", "lamb"): "🐏 Баранина, 170₽/шт",
    ("semi-finished", "dumplings"): "🥟 Пельмени, 500 г — 750₽",
    ("semi-finished", "cutlets-beef-pork"): "🧆 Котлеты гов./свин., 120₽/шт",
    ("semi-finished", "beef-pancakes"): "🥞 Блинчики с говядиной, 120₽/шт",
    ("semi-finished", "turkey-broccoli-cutlets"): (
        "🦃🥦 Котлеты из индейки, 150₽/шт"
    ),
    ("bird-cherry-cake", "regular"): "🎂 Торт 1-2 кг, 250₽ за 100 г",
    ("bird-cherry-cake", "mini"): "🍰 Мини-торт 500 г - 1 кг, 270₽ за 100 г",
}

FULFILLMENT_BUTTON_LABELS: tuple[tuple[str, str], ...] = (
    ("delivery", "🚚 Доставка"),
    ("pickup", "🏠 Самовывоз"),
)
DELIVERY_ADDRESS_TYPE_BUTTON_LABELS: tuple[tuple[str, str], ...] = (
    ("door", "🏠 До двери"),
    ("metro", "🚇 До метро"),
)
DELIVERY_DATE_BUTTON_LABELS: tuple[tuple[str, str], ...] = (
    ("today", "📅 Сегодня"),
    ("tomorrow", "📅 Завтра"),
    ("day_after_tomorrow", "📅 Послезавтра"),
)
DELIVERY_TIME_WINDOW_BUTTON_LABELS: tuple[tuple[str, str], ...] = (
    ("11-14", "🕚 11-14"),
    ("14-18", "🕑 14-18"),
    ("18-22", "🕕 18-22"),
)

PICKUP_POINT_LABELS: tuple[tuple[str, str], ...] = (
    (
        "yasenevo",
        "м. Ясенево, ул. Айвазовского д. 2 а "
        "(двухэтажное здание, ориентир вывеска Озон)",
    ),
    (
        "novomoskovskaya",
        "м. Новомосковская, пр. Куприна 30 к. 1 "
        "(ориентир магазин Магнит)",
    ),
    (
        "shchukinskaya",
        "м. Щукинская, ул. Академика Бочвара 5 к.1 "
        "(ориентир вывеска «Библиотека»)",
    ),
)

CAKE_WEIGHT_BUTTON_LABELS: dict[str, tuple[tuple[str, str], ...]] = {
    "regular": (
        ("1", "⚖️ 1 кг"),
        ("1.5", "⚖️ 1.5 кг"),
        ("2", "⚖️ 2 кг"),
    ),
    "mini": (
        ("0.5", "⚖️ 500 г"),
        ("1", "⚖️ 1 кг"),
    ),
}
CAKE_COUNT_BUTTON_LABELS: tuple[tuple[str, str], ...] = (
    ("1", "🎂 1 шт"),
    ("2", "🎂 2 шт"),
    ("3", "🎂 3 шт"),
)
MANUAL_CAKE_WEIGHT_CALLBACK = f"{CAKE_WEIGHT_CALLBACK_PREFIX}manual"
MANUAL_CAKE_COUNT_CALLBACK = f"{CAKE_COUNT_CALLBACK_PREFIX}manual"
MANUAL_BUUZY_COUNT_CALLBACK = f"{BUUZY_COUNT_CALLBACK_PREFIX}manual"
MANUAL_SEMI_FINISHED_AMOUNT_CALLBACK = (
    f"{SEMI_FINISHED_AMOUNT_CALLBACK_PREFIX}manual"
)
MANUAL_DELIVERY_DATE_CALLBACK = f"{DELIVERY_DATE_CALLBACK_PREFIX}manual"
MANUAL_DELIVERY_TIME_WINDOW_CALLBACK = (
    f"{DELIVERY_TIME_WINDOW_CALLBACK_PREFIX}manual"
)
MANUAL_DELIVERY_SLOT_CALLBACK = f"{DELIVERY_SLOT_CALLBACK_PREFIX}manual"
BUUZY_COUNT_BUTTON_LABELS: dict[str, tuple[tuple[str, str], ...]] = {
    "hot-buuzy": (
        ("10", "🏠 10 шт"),
        ("30", "🚚 30 шт"),
        ("50", "50 шт"),
        ("100", "100 шт"),
    ),
    "frozen-buuzy": (
        ("10", "🏠 10 шт"),
        ("25", "🚚 25 шт"),
        ("50", "50 шт"),
        ("100", "100 шт"),
    ),
}
SEMI_FINISHED_AMOUNT_BUTTON_LABELS: dict[str, tuple[tuple[str, str], ...]] = {
    "dumplings": (
        ("500 г", "🥟 500 г"),
        ("1 кг", "🥟 1 кг"),
        ("1.5 кг", "🥟 1.5 кг"),
        ("2 кг", "🥟 2 кг"),
    ),
    "cutlets-beef-pork": (
        ("5", "🧆 5 шт"),
        ("10", "🧆 10 шт"),
        ("15", "🧆 15 шт"),
        ("20", "🧆 20 шт"),
    ),
    "beef-pancakes": (
        ("5", "🥞 5 шт"),
        ("10", "🥞 10 шт"),
        ("15", "🥞 15 шт"),
        ("20", "🥞 20 шт"),
    ),
    "turkey-broccoli-cutlets": (
        ("5", "🦃 5 шт"),
        ("10", "🦃 10 шт"),
        ("15", "🦃 15 шт"),
        ("20", "🦃 20 шт"),
    ),
}


def build_category_keyboard(cart_items_count: int = 0) -> InlineKeyboardMarkup:
    """Build the product category selection keyboard.

    :param cart_items_count: Number of products currently stored in the cart.
    :type cart_items_count: int
    :returns: Inline keyboard with category buttons and cart access.
    :rtype: InlineKeyboardMarkup
    """

    buttons = [
        [
            InlineKeyboardButton(
                text=_category_button_text(category),
                callback_data=f"{CATEGORY_CALLBACK_PREFIX}{category.slug}",
            )
        ]
        for category in PRODUCT_CATALOG
    ]
    cart_label = (
        f"🧺 Корзина ({cart_items_count})"
        if cart_items_count > 0
        else "🧺 Корзина"
    )
    buttons.append(
        [
            InlineKeyboardButton(
                text=cart_label,
                callback_data=OPEN_CART_CALLBACK,
            )
        ]
    )
    buttons.append(_cancel_row())

    return InlineKeyboardMarkup(inline_keyboard=buttons)


def build_open_cart_only_keyboard(cart_items_count: int = 0) -> InlineKeyboardMarkup:
    """Build a one-row keyboard that only opens the cart.

    Used under validation hints so the customer can fix quantities in the cart.

    :param cart_items_count: Number of products currently stored in the cart.
    :type cart_items_count: int
    :returns: Inline keyboard with a single open-cart button.
    :rtype: InlineKeyboardMarkup
    """

    cart_label = (
        f"🧺 Корзина ({cart_items_count})"
        if cart_items_count > 0
        else "🧺 Корзина"
    )
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=cart_label,
                    callback_data=OPEN_CART_CALLBACK,
                )
            ]
        ]
    )


def build_variant_keyboard(category: ProductCategory) -> InlineKeyboardMarkup:
    """Build the product variant selection keyboard for a category.

    :param category: Selected product category.
    :type category: ProductCategory
    :returns: Inline keyboard with variants and a back button.
    :rtype: InlineKeyboardMarkup
    """

    buttons = [
        [
            InlineKeyboardButton(
                text=_variant_button_text(category, variant.slug, variant.title),
                callback_data=(
                    f"{VARIANT_CALLBACK_PREFIX}{category.slug}:{variant.slug}"
                ),
            )
        ]
        for variant in category.variants
    ]
    buttons.append(
        [
            InlineKeyboardButton(
                text="🔙 Назад к категориям",
                callback_data=BACK_TO_CATEGORIES_CALLBACK,
            )
        ]
    )
    buttons.append(_cancel_row())

    return InlineKeyboardMarkup(inline_keyboard=buttons)


def build_fulfillment_keyboard() -> InlineKeyboardMarkup:
    """Build one screen for choosing fulfillment and destination.

    :returns: Inline keyboard with delivery action, pickup points, and navigation.
    :rtype: InlineKeyboardMarkup
    """

    buttons: list[list[InlineKeyboardButton]] = [
        [
            InlineKeyboardButton(
                text="🚚 Доставка",
                callback_data=f"{FULFILLMENT_CALLBACK_PREFIX}delivery",
            )
        ],
    ]
    buttons.extend(
        [
            InlineKeyboardButton(
                text=f"🏠 Самовывоз: {_pickup_point_short_label(value, label)}",
                callback_data=f"{PICKUP_POINT_CALLBACK_PREFIX}{value}",
            )
        ]
        for value, label in PICKUP_POINT_LABELS
    )

    return InlineKeyboardMarkup(inline_keyboard=buttons + _navigation_rows())


def build_delivery_address_type_keyboard() -> InlineKeyboardMarkup:
    """Build the keyboard for choosing delivery destination type.

    :returns: Inline keyboard with delivery-to-door and delivery-to-metro
        choices plus navigation actions.
    :rtype: InlineKeyboardMarkup
    """

    buttons = [
        [
            InlineKeyboardButton(
                text=label,
                callback_data=f"{DELIVERY_ADDRESS_TYPE_CALLBACK_PREFIX}{value}",
            )
        ]
        for value, label in DELIVERY_ADDRESS_TYPE_BUTTON_LABELS
    ]

    return InlineKeyboardMarkup(inline_keyboard=buttons + _navigation_rows())


def build_delivery_date_keyboard() -> InlineKeyboardMarkup:
    """Build the keyboard for choosing delivery or pickup date.

    :returns: Inline keyboard with nearby date choices and manual input.
    :rtype: InlineKeyboardMarkup
    """

    buttons = [
        [
            InlineKeyboardButton(
                text=label,
                callback_data=f"{DELIVERY_DATE_CALLBACK_PREFIX}{value}",
            )
        ]
        for value, label in DELIVERY_DATE_BUTTON_LABELS
    ]
    buttons.append(
        [
            InlineKeyboardButton(
                text="✍️ Ввести дату вручную",
                callback_data=MANUAL_DELIVERY_DATE_CALLBACK,
            )
        ]
    )

    return InlineKeyboardMarkup(inline_keyboard=buttons + _navigation_rows())


def build_delivery_time_window_keyboard() -> InlineKeyboardMarkup:
    """Build the keyboard for choosing delivery or pickup time window.

    :returns: Inline keyboard with standard time windows and manual input.
    :rtype: InlineKeyboardMarkup
    """

    buttons = [
        [
            InlineKeyboardButton(
                text=label,
                callback_data=f"{DELIVERY_TIME_WINDOW_CALLBACK_PREFIX}{value}",
            )
        ]
        for value, label in DELIVERY_TIME_WINDOW_BUTTON_LABELS
    ]
    buttons.append(
        [
            InlineKeyboardButton(
                text="✍️ Другое время",
                callback_data=MANUAL_DELIVERY_TIME_WINDOW_CALLBACK,
            )
        ]
    )

    return InlineKeyboardMarkup(inline_keyboard=buttons + _navigation_rows())


def build_delivery_slot_keyboard() -> InlineKeyboardMarkup:
    """Build the keyboard for choosing a combined date and time slot.

    :returns: Inline keyboard with common date-time slots and manual input.
    :rtype: InlineKeyboardMarkup
    """

    slots: tuple[tuple[str, str], ...] = (
        ("today|11-14", "Сегодня 11-14"),
        ("today|14-18", "Сегодня 14-18"),
        ("today|18-22", "Сегодня 18-22"),
        ("tomorrow|11-14", "Завтра 11-14"),
        ("tomorrow|14-18", "Завтра 14-18"),
        ("tomorrow|18-22", "Завтра 18-22"),
        ("day_after_tomorrow|11-14", "Послезавтра 11-14"),
        ("day_after_tomorrow|14-18", "Послезавтра 14-18"),
        ("day_after_tomorrow|18-22", "Послезавтра 18-22"),
    )
    buttons = [
        [
            InlineKeyboardButton(
                text=label,
                callback_data=f"{DELIVERY_SLOT_CALLBACK_PREFIX}{value}",
            )
        ]
        for value, label in slots
    ]
    buttons.append(
        [
            InlineKeyboardButton(
                text="✍️ Ввести дату и время вручную",
                callback_data=MANUAL_DELIVERY_SLOT_CALLBACK,
            )
        ]
    )

    return InlineKeyboardMarkup(inline_keyboard=buttons + _navigation_rows())


def build_comment_keyboard() -> InlineKeyboardMarkup:
    """Build the keyboard that lets the customer skip the comment.

    :returns: Inline keyboard with skip, back, and cancel buttons.
    :rtype: InlineKeyboardMarkup
    """

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Пропустить",
                    callback_data=SKIP_COMMENT_CALLBACK,
                )
            ]
        ]
        + _navigation_rows()
    )


def build_navigation_keyboard() -> InlineKeyboardMarkup:
    """Build the common navigation keyboard for text-input order steps.

    :returns: Inline keyboard with back and cancel buttons.
    :rtype: InlineKeyboardMarkup
    """

    return InlineKeyboardMarkup(inline_keyboard=_navigation_rows())


def build_address_input_keyboard(show_use_last_address: bool) -> InlineKeyboardMarkup:
    """Build the address-step keyboard with optional quick profile shortcut.

    :param show_use_last_address: Whether to show the "use last address"
        action button.
    :type show_use_last_address: bool
    :returns: Inline keyboard with optional shortcut, back, and cancel actions.
    :rtype: InlineKeyboardMarkup
    """

    buttons: list[list[InlineKeyboardButton]] = []
    if show_use_last_address:
        buttons.append(
            [
                InlineKeyboardButton(
                    text="🏷 Использовать прошлый адрес",
                    callback_data=USE_LAST_ADDRESS_CALLBACK,
                )
            ]
        )
    return InlineKeyboardMarkup(inline_keyboard=buttons + _navigation_rows())


def build_phone_keyboard() -> ReplyKeyboardMarkup:
    """Build the reply keyboard for sharing the customer's phone number.

    :returns: Reply keyboard with a contact-request button.
    :rtype: ReplyKeyboardMarkup
    """

    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(
                    text="📱 Отправить контакт",
                    request_contact=True,
                )
            ]
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
        input_field_placeholder="+79991234567",
    )


def build_phone_shortcuts_keyboard(show_use_last_phone: bool) -> InlineKeyboardMarkup:
    """Build optional phone shortcuts for the phone input step.

    :param show_use_last_phone: Whether to show the "use last phone" action.
    :type show_use_last_phone: bool
    :returns: Inline keyboard with optional shortcut and navigation actions.
    :rtype: InlineKeyboardMarkup
    """

    buttons: list[list[InlineKeyboardButton]] = []
    if show_use_last_phone:
        buttons.append(
            [
                InlineKeyboardButton(
                    text="📱 Использовать прошлый телефон",
                    callback_data=USE_LAST_PHONE_CALLBACK,
                )
            ]
        )
    return InlineKeyboardMarkup(inline_keyboard=buttons + _navigation_rows())


def build_pickup_point_keyboard() -> InlineKeyboardMarkup:
    """Build the keyboard for choosing a pickup point.

    :returns: Inline keyboard with pickup point buttons and navigation actions.
    :rtype: InlineKeyboardMarkup
    """

    buttons = [
        [
            InlineKeyboardButton(
                text=_pickup_point_short_label(value, label),
                callback_data=f"{PICKUP_POINT_CALLBACK_PREFIX}{value}",
            )
        ]
        for value, label in PICKUP_POINT_LABELS
    ]

    return InlineKeyboardMarkup(inline_keyboard=buttons + _navigation_rows())


def build_cake_weight_keyboard(variant_slug: str = "regular") -> InlineKeyboardMarkup:
    """Build the keyboard for selecting regular cake weight.

    :param variant_slug: Stable cake variant identifier from the catalog.
    :type variant_slug: str
    :returns: Inline keyboard with preset weights, manual input, and navigation.
    :rtype: InlineKeyboardMarkup
    """

    weight_buttons = CAKE_WEIGHT_BUTTON_LABELS.get(
        variant_slug,
        CAKE_WEIGHT_BUTTON_LABELS["regular"],
    )
    buttons = [
        [
            InlineKeyboardButton(
                text=label,
                callback_data=f"{CAKE_WEIGHT_CALLBACK_PREFIX}{value}",
            )
        ]
        for value, label in weight_buttons
    ]
    buttons.append(
        [
            InlineKeyboardButton(
                text="✍️ Ввести вес вручную",
                callback_data=MANUAL_CAKE_WEIGHT_CALLBACK,
            )
        ]
    )

    return InlineKeyboardMarkup(inline_keyboard=buttons + _navigation_rows())


def build_cake_combo_keyboard(variant_slug: str = "regular") -> InlineKeyboardMarkup:
    """Build preset weight and piece count combinations for cake orders.

    One row per catalog weight with three count buttons (matrix layout).

    :param variant_slug: ``regular`` or ``mini`` cake variant from the catalog.
    :type variant_slug: str
    :returns: Inline keyboard with combo presets, manual weight entry, and nav.
    :rtype: InlineKeyboardMarkup
    """

    weight_rows = CAKE_WEIGHT_BUTTON_LABELS.get(
        variant_slug,
        CAKE_WEIGHT_BUTTON_LABELS["regular"],
    )
    combo_rows: list[list[InlineKeyboardButton]] = []
    for weight_value, weight_label in weight_rows:
        count_buttons: list[InlineKeyboardButton] = []
        for count_value, _count_label in CAKE_COUNT_BUTTON_LABELS:
            combo_text = f"{weight_label} × {count_value} шт"
            if len(combo_text) > 64:
                combo_text = f"{weight_value}×{count_value}шт"
            count_buttons.append(
                InlineKeyboardButton(
                    text=combo_text,
                    callback_data=(
                        f"{CAKE_COMBO_CALLBACK_PREFIX}{variant_slug}:"
                        f"{weight_value}:{count_value}"
                    ),
                )
            )
        combo_rows.append(count_buttons)

    combo_rows.append(
        [
            InlineKeyboardButton(
                text="✍️ Ввести вес вручную",
                callback_data=MANUAL_CAKE_WEIGHT_CALLBACK,
            )
        ]
    )

    return InlineKeyboardMarkup(inline_keyboard=combo_rows + _navigation_rows())


def build_cake_count_keyboard() -> InlineKeyboardMarkup:
    """Build the keyboard for selecting regular cake count.

    :returns: Inline keyboard with preset counts, manual input, and navigation.
    :rtype: InlineKeyboardMarkup
    """

    buttons = [
        [
            InlineKeyboardButton(
                text=label,
                callback_data=f"{CAKE_COUNT_CALLBACK_PREFIX}{value}",
            )
        ]
        for value, label in CAKE_COUNT_BUTTON_LABELS
    ]
    buttons.append(
        [
            InlineKeyboardButton(
                text="✍️ Ввести количество вручную",
                callback_data=MANUAL_CAKE_COUNT_CALLBACK,
            )
        ]
    )

    return InlineKeyboardMarkup(inline_keyboard=buttons + _navigation_rows())


def build_buuzy_count_keyboard(category_slug: str) -> InlineKeyboardMarkup:
    """Build the keyboard for choosing a buuzy piece count.

    :param category_slug: Stable category identifier from the catalog.
    :type category_slug: str
    :returns: Inline keyboard with preset counts, manual input, and navigation.
    :rtype: InlineKeyboardMarkup
    """

    count_buttons = BUUZY_COUNT_BUTTON_LABELS.get(category_slug, ())
    buttons = [
        [
            InlineKeyboardButton(
                text=label,
                callback_data=f"{BUUZY_COUNT_CALLBACK_PREFIX}{value}",
            )
            for value, label in count_buttons[index : index + 2]
        ]
        for index in range(0, len(count_buttons), 2)
    ]
    buttons.append(
        [
            InlineKeyboardButton(
                text="✍️ Ввести вручную",
                callback_data=MANUAL_BUUZY_COUNT_CALLBACK,
            )
        ]
    )

    return InlineKeyboardMarkup(inline_keyboard=buttons + _navigation_rows())


def build_semi_finished_amount_keyboard(variant_slug: str) -> InlineKeyboardMarkup:
    """Build the keyboard for choosing semi-finished product amount.

    :param variant_slug: Stable product variant identifier from the catalog.
    :type variant_slug: str
    :returns: Inline keyboard with preset amounts, manual input, and navigation.
    :rtype: InlineKeyboardMarkup
    """

    amount_buttons = SEMI_FINISHED_AMOUNT_BUTTON_LABELS.get(variant_slug, ())
    buttons = [
        [
            InlineKeyboardButton(
                text=label,
                callback_data=f"{SEMI_FINISHED_AMOUNT_CALLBACK_PREFIX}{value}",
            )
            for value, label in amount_buttons[index : index + 2]
        ]
        for index in range(0, len(amount_buttons), 2)
    ]
    buttons.append(
        [
            InlineKeyboardButton(
                text="✍️ Ввести вручную",
                callback_data=MANUAL_SEMI_FINISHED_AMOUNT_CALLBACK,
            )
        ]
    )

    return InlineKeyboardMarkup(inline_keyboard=buttons + _navigation_rows())


def build_preview_keyboard() -> InlineKeyboardMarkup:
    """Build the order preview action keyboard.

    :returns: Inline keyboard for confirm, edit, and cancel actions.
    :rtype: InlineKeyboardMarkup
    """

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✅ Отправить",
                    callback_data=CONFIRM_ORDER_CALLBACK,
                )
            ],
            [
                InlineKeyboardButton(
                    text="✏️ Исправить",
                    callback_data=EDIT_ORDER_CALLBACK,
                ),
                InlineKeyboardButton(
                    text="❌ Отменить",
                    callback_data=CANCEL_ORDER_CALLBACK,
                ),
            ],
        ]
    )


def build_cart_keyboard(item_count: int) -> InlineKeyboardMarkup:
    """Build the cart action keyboard.

    Each cart line is shown in the message text above; buttons only carry
    short actions so labels stay within Telegram inline limits on phones.

    :param item_count: Number of product positions currently in the cart.
    :type item_count: int
    :returns: Inline keyboard with per-item removal and common cart actions.
    :rtype: InlineKeyboardMarkup
    """

    item_rows = [
        [
            InlineKeyboardButton(
                text=f"🗑 Удалить поз. {index}",
                callback_data=f"{REMOVE_CART_ITEM_CALLBACK_PREFIX}{index}",
            )
        ]
        for index in range(1, item_count + 1)
    ]

    return InlineKeyboardMarkup(
        inline_keyboard=item_rows
        + [
            [
                InlineKeyboardButton(
                    text="➕ Добавить ещё товар",
                    callback_data=ADD_MORE_ITEM_CALLBACK,
                )
            ],
            [
                InlineKeyboardButton(
                    text="✅ Перейти к оформлению",
                    callback_data=CHECKOUT_ORDER_CALLBACK,
                )
            ],
            [
                InlineKeyboardButton(
                    text="🗑 Очистить корзину",
                    callback_data=CLEAR_CART_CALLBACK,
                )
            ],
        ]
    )


def build_quick_checkout_keyboard() -> InlineKeyboardMarkup:
    """Build the quick actions keyboard after the first added item.

    :returns: Inline keyboard with checkout and add-more actions.
    :rtype: InlineKeyboardMarkup
    """

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✅ Оформить",
                    callback_data=CHECKOUT_ORDER_CALLBACK,
                )
            ],
            [
                InlineKeyboardButton(
                    text="➕ Добавить ещё товар",
                    callback_data=ADD_MORE_ITEM_CALLBACK,
                )
            ],
            _cancel_row(),
        ]
    )


def _navigation_rows() -> list[list[InlineKeyboardButton]]:
    """Build reusable back and cancel rows for order-step keyboards.

    :returns: Inline keyboard rows with navigation actions.
    :rtype: list[list[InlineKeyboardButton]]
    """

    return [
        [
            InlineKeyboardButton(
                text="Назад",
                callback_data=BACK_ORDER_CALLBACK,
            ),
            InlineKeyboardButton(
                text="❌ Отменить заказ",
                callback_data=CANCEL_ORDER_CALLBACK,
            ),
        ]
    ]


def _cancel_row() -> list[InlineKeyboardButton]:
    """Build a single cancel button row.

    :returns: Inline keyboard row with the cancel action.
    :rtype: list[InlineKeyboardButton]
    """

    return [
        InlineKeyboardButton(
            text="❌ Отменить заказ",
            callback_data=CANCEL_ORDER_CALLBACK,
        )
    ]


def _category_button_text(category: ProductCategory) -> str:
    """Build the customer-facing category button label.

    :param category: Product category shown in the inline keyboard.
    :type category: ProductCategory
    :returns: Category label with an emoji prefix when one is configured.
    :rtype: str
    """

    return CATEGORY_BUTTON_LABELS.get(category.slug, category.title)


def _variant_button_text(
    category: ProductCategory,
    variant_slug: str,
    fallback_title: str,
) -> str:
    """Build the customer-facing product variant button label.

    :param category: Product category that owns the variant.
    :type category: ProductCategory
    :param variant_slug: Stable variant identifier from the catalog.
    :type variant_slug: str
    :param fallback_title: Catalog title used when no custom label exists.
    :type fallback_title: str
    :returns: Variant label with emoji when one is configured.
    :rtype: str
    """

    return VARIANT_BUTTON_LABELS.get((category.slug, variant_slug), fallback_title)


def _pickup_point_short_label(point_value: str, fallback_label: str) -> str:
    """Build a compact pickup-point button label.

    :param point_value: Stable pickup point identifier from callback payload.
    :type point_value: str
    :param fallback_label: Full pickup point label from configuration.
    :type fallback_label: str
    :returns: Shortened label suitable for inline buttons.
    :rtype: str
    """

    short_labels = {
        "yasenevo": "м. Ясенево",
        "novomoskovskaya": "м. Новомосковская",
        "shchukinskaya": "м. Щукинская",
    }
    return short_labels.get(point_value, fallback_label)


def build_edit_field_keyboard() -> InlineKeyboardMarkup:
    """Build the keyboard for selecting one order field to edit.

    :returns: Inline keyboard with all editable order fields.
    :rtype: InlineKeyboardMarkup
    """

    buttons = [
        [
            InlineKeyboardButton(
                text=label,
                callback_data=f"{EDIT_FIELD_CALLBACK_PREFIX}{field_name}",
            )
        ]
        for field_name, label in EDITABLE_FIELDS
    ]
    buttons.append(
        [
            InlineKeyboardButton(
                text="Назад к итогу",
                callback_data="order:edit:back",
            )
        ]
    )

    return InlineKeyboardMarkup(inline_keyboard=buttons)
