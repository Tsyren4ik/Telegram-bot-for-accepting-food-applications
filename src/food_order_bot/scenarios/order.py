"""Structured order intake scenario."""

from __future__ import annotations

import logging
import re
from datetime import datetime, timedelta
from typing import Any

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError, TelegramBadRequest
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    CallbackQuery,
    ErrorEvent,
    InlineKeyboardMarkup,
    Message,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
    User,
)

from food_order_bot.config.catalog import get_category, get_variant
from food_order_bot.config.settings import AppConfig
from food_order_bot.keyboards.order import (
    ADD_MORE_ITEM_CALLBACK,
    BACK_ORDER_CALLBACK,
    BACK_TO_CATEGORIES_CALLBACK,
    BUUZY_COUNT_CALLBACK_PREFIX,
    CAKE_COMBO_CALLBACK_PREFIX,
    CAKE_COUNT_CALLBACK_PREFIX,
    CAKE_WEIGHT_CALLBACK_PREFIX,
    CANCEL_ORDER_CALLBACK,
    CATEGORY_CALLBACK_PREFIX,
    CHECKOUT_ORDER_CALLBACK,
    CLEAR_CART_CALLBACK,
    CONFIRM_ORDER_CALLBACK,
    DELIVERY_SLOT_CALLBACK_PREFIX,
    EDIT_FIELD_CALLBACK_PREFIX,
    EDIT_ORDER_CALLBACK,
    FULFILLMENT_CALLBACK_PREFIX,
    OPEN_CART_CALLBACK,
    PICKUP_POINT_CALLBACK_PREFIX,
    PICKUP_POINT_LABELS,
    REMOVE_CART_ITEM_CALLBACK_PREFIX,
    SEMI_FINISHED_AMOUNT_CALLBACK_PREFIX,
    SKIP_COMMENT_CALLBACK,
    USE_LAST_ADDRESS_CALLBACK,
    USE_LAST_PHONE_CALLBACK,
    VARIANT_CALLBACK_PREFIX,
    build_address_input_keyboard,
    build_buuzy_count_keyboard,
    build_cake_combo_keyboard,
    build_cake_count_keyboard,
    build_cart_keyboard,
    build_category_keyboard,
    build_open_cart_only_keyboard,
    build_comment_keyboard,
    build_delivery_slot_keyboard,
    build_edit_field_keyboard,
    build_fulfillment_keyboard,
    build_navigation_keyboard,
    build_phone_keyboard,
    build_phone_shortcuts_keyboard,
    build_pickup_point_keyboard,
    build_preview_keyboard,
    build_quick_checkout_keyboard,
    build_semi_finished_amount_keyboard,
    build_variant_keyboard,
)
from food_order_bot.keyboards.start import (
    START_ORDER_CALLBACK,
    build_start_order_keyboard,
)
from food_order_bot.models import (
    OrderDraft,
    OrderItem,
    build_cart_preview,
    build_customer_order_compact_preview,
    build_customer_order_preview,
)
from food_order_bot.services.auto_reply import build_order_auto_reply
from food_order_bot.services.orders import send_order_to_manager
from food_order_bot.services.recent_orders import (
    get_recent_profile,
    save_recent_profile,
)
from food_order_bot.services.validation import (
    normalize_optional_text,
    normalize_phone,
    normalize_required_text,
    parse_positive_amount,
    parse_positive_piece_count,
)

logger = logging.getLogger(__name__)
router = Router(name="order")

ASK_CATEGORY_TEXT = "Выберите категорию:"
ASK_VARIANT_TEXT = "Выберите вариант:"
ASK_FULFILLMENT_TEXT = "Выберите вариант получения:"
ASK_AMOUNT_TEXT = "Введите вес в кг/г или количество: 1.5 кг, 500 г, 10 шт."
REGULAR_CAKE_DESCRIPTION_TEXT = (
    "🎂 <b>Торт 1-2 кг</b>\n\n"
    "Состав: бисквитные коржи на основе черемуховой муки.\n"
    "Крем: сливки, сметана, сахарная пудра, кремчиз.\n\n"
    "Цена: 250₽ за 100 г.\n"
    "Вес: от 1 кг до 2 кг."
)
MINI_CAKE_DESCRIPTION_TEXT = (
    "🍰 <b>Мини-торт</b>\n\n"
    "Черемуховый торт, мини. Удобный формат примерно от 100 г.\n\n"
    "Цена: 270₽ за 100 г.\n"
    "Вес: от 500 г до 1 кг."
)
ASK_CAKE_COMBO_TEXT = "🎯 <b>Выберите вес и количество одной кнопкой.</b>"
ASK_MANUAL_CAKE_WEIGHT_TEXT = (
    "✍️ Введите вес торта от 1 до 2 кг, например 1.5 кг."
)
ASK_CAKE_COUNT_TEXT = "🔢 <b>Сколько тортов добавить?</b>"
ASK_MANUAL_CAKE_COUNT_TEXT = (
    "✍️ Введите количество тортов целым числом, например 2."
)
ASK_DELIVERY_ADDRESS_TEXT = (
    "📍 <b>Куда доставить заказ?</b>\n\n"
    "Напишите адрес одним сообщением:\n\n"
    "🏠 Улица, дом, корпус/строение\n"
    "🚪 Подъезд, этаж, квартира/офис\n"
    "🔐 Домофон или код, если есть\n"
    "🧭 Ориентир, если сложно найти\n\n"
    "Пример:\n"
    "<code>пр-т Вернадского, д. 39, к. 1, подъезд 2, этаж 7, "
    "кв. 84, домофон 84К</code>\n\n"
    "🚚 Стоимость доставки до двери: 600-950₽."
)
ASK_DELIVERY_METRO_TEXT = (
    "🚇 <b>До какой станции метро доставить?</b>\n\n"
    "Напишите название станции и удобное место встречи.\n\n"
    "Пример:\n"
    "<code>м. Ясенево, выход 1, у входа в ТЦ</code>\n\n"
    "🚚 Стоимость доставки до метро: 450-600₽."
)
ASK_DELIVERY_TYPE_TEXT = "🚚 <b>Как доставить заказ?</b>"
ASK_PICKUP_ADDRESS_TEXT = "Выберите удобную точку самовывоза:"
ASK_DELIVERY_SLOT_TEXT = (
    "🕒 <b>Когда удобно получить заказ?</b>\n\n"
    "Выберите слот кнопкой или введите дату и время вручную."
)
ASK_MANUAL_DELIVERY_SLOT_TEXT = (
    "✍️ Введите дату и время одним сообщением, например "
    "<code>Завтра, 14-18</code>."
)
ASK_PHONE_TEXT = (
    "📞 <b>Укажите номер телефона</b>\n\n"
    "Нужен мобильный номер РФ, чтобы менеджер мог уточнить заказ.\n\n"
    "Примеры:\n"
    "<code>+79991234567</code>\n"
    "<code>89991234567</code>\n"
    "<code>8 (999) 123-45-67</code>\n\n"
    "Можно нажать кнопку <b>📱 Отправить контакт</b>."
)
PHONE_ERROR_TEXT = (
    "❌ Не похоже на мобильный номер РФ.\n\n"
    "Введите номер в формате:\n"
    "<code>+79991234567</code>\n"
    "или\n"
    "<code>8 (999) 123-45-67</code>"
)
ASK_COMMENT_TEXT = "Комментарий к заказу. Можно пропустить."
RANDOM_MESSAGE_TEXT = (
    "Похоже, это заказ вручную. Чтобы не потерять детали, лучше оформить "
    "через бот кнопкой ниже. Если хотите вручную, отправьте менеджеру одним "
    "сообщением товар, количество, адрес, время и телефон."
)
AUTO_REPLY_COMMAND_TEXT = "Готовый автоответ для клиента:"
CANCELLED_TEXT = "Заказ отменен. Можно начать заново через /start."
STALE_ACTION_TEXT = "Кнопка устарела. Начните заново через /start."
BUTTON_ONLY_TEXT = "Выберите действие кнопкой."
UNKNOWN_COMMAND_TEXT = "Команда не найдена. Для оформления заказа нажмите /start."
TECHNICAL_ERROR_TEXT = "Временная техническая ошибка. Попробуйте еще раз."
BUUZY_DELIVERY_MINIMUMS: dict[str, int] = {
    "hot-buuzy": 30,
    "frozen-buuzy": 25,
}
BUUZY_PICKUP_MINIMUM = 10
REGULAR_CAKE_CATEGORY_SLUG = "bird-cherry-cake"
REGULAR_CAKE_VARIANT_SLUG = "regular"
MINI_CAKE_VARIANT_SLUG = "mini"
REGULAR_CAKE_MIN_WEIGHT_KG = 1.0
REGULAR_CAKE_MAX_WEIGHT_KG = 2.0
MINI_CAKE_MIN_WEIGHT_KG = 0.5
MINI_CAKE_MAX_WEIGHT_KG = 1.0
SEMI_FINISHED_CATEGORY_SLUG = "semi-finished"
SEMI_FINISHED_PIECE_VARIANT_SLUGS = {
    "cutlets-beef-pork",
    "beef-pancakes",
    "turkey-broccoli-cutlets",
}
FULFILLMENT_METHODS: dict[str, str] = {
    "delivery": "Доставка",
    "pickup": "Самовывоз",
}
DELIVERY_ADDRESS_TYPES: dict[str, str] = {
    "door": "До двери",
    "metro": "До метро",
}


def _is_expired_callback_query_error(error: TelegramBadRequest) -> bool:
    """Check whether Telegram rejected an outdated callback-query answer.

    :param error: Telegram bad-request exception raised by aiogram.
    :type error: TelegramBadRequest
    :returns: ``True`` when callback query is expired or invalid, else ``False``.
    :rtype: bool
    """

    message = str(error).lower()
    return "query is too old" in message or "query id is invalid" in message
DELIVERY_TIME_WINDOWS = {"11-14", "14-18", "18-22"}
PICKUP_POINTS: dict[str, str] = {
    pickup_point_key: label for pickup_point_key, label in PICKUP_POINT_LABELS
}


class OrderStates(StatesGroup):
    """Represent the customer position inside the order scenario."""

    choosing_category = State()
    choosing_variant = State()
    choosing_fulfillment = State()
    choosing_cake_weight = State()
    entering_cake_weight = State()
    choosing_cake_count = State()
    entering_cake_count = State()
    choosing_buuzy_count = State()
    choosing_semi_finished_amount = State()
    entering_quantity = State()
    quick_checkout = State()
    reviewing_cart = State()
    entering_address = State()
    choosing_delivery_slot = State()
    entering_delivery_slot = State()
    entering_phone = State()
    entering_comment = State()
    preview = State()
    choosing_edit_field = State()


@router.callback_query(F.data == START_ORDER_CALLBACK)
async def handle_start_order(callback: CallbackQuery, state: FSMContext) -> None:
    """Start a new structured order draft from the entry button.

    :param callback: Callback query from the start order button.
    :type callback: CallbackQuery
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :returns: None.
    :rtype: None
    :side effects: Clears previous draft data, stores Telegram profile fields,
        and sends the category selection step.
    """

    try:
        await callback.answer()
    except TelegramBadRequest as error:
        if not _is_expired_callback_query_error(error):
            raise
        logger.info(
            "Skipped expired callback answer for start order telegram_id=%s",
            callback.from_user.id if callback.from_user is not None else None,
        )
    await _start_new_order_from_callback(callback, state)


@router.message(Command("cancel"))
async def handle_cancel_command(message: Message, state: FSMContext) -> None:
    """Cancel the current order draft from a command.

    :param message: Incoming Telegram message with the ``/cancel`` command.
    :type message: Message
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :returns: None.
    :rtype: None
    :side effects: Clears FSM data and sends the order restart button.
    """

    await state.clear()
    if message.from_user is not None:
        logger.info(
            "Order cancelled by command for telegram_id=%s",
            message.from_user.id,
        )
    await message.answer(CANCELLED_TEXT, reply_markup=build_start_order_keyboard())


@router.message(Command("autoresponse", "auto_reply"))
async def handle_auto_reply_template(
    message: Message,
    config: AppConfig,
) -> None:
    """Send the prepared customer auto-reply template to the manager.

    :param message: Incoming Telegram message with the template command.
    :type message: Message
    :param config: Parsed application configuration with public bot link.
    :type config: AppConfig
    :returns: None.
    :rtype: None
    :side effects: Sends the ready-to-copy auto-reply text to the chat.
    """

    await message.answer(
        f"{AUTO_REPLY_COMMAND_TEXT}\n\n"
        f"{build_order_auto_reply(config.bot.public_link)}"
    )


@router.callback_query(
    StateFilter(OrderStates.choosing_category),
    F.data.startswith(CATEGORY_CALLBACK_PREFIX),
)
async def handle_category(callback: CallbackQuery, state: FSMContext) -> None:
    """Save the selected category and ask for a product variant.

    :param callback: Callback query with a category slug.
    :type callback: CallbackQuery
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :returns: None.
    :rtype: None
    :side effects: Updates the order draft in FSM data and sends variants.
    """

    category_slug = _strip_prefix(callback.data, CATEGORY_CALLBACK_PREFIX)
    category = get_category(category_slug)
    if category is None:
        await callback.answer("Категория устарела. Выберите заново.", show_alert=True)
        return

    await callback.answer()
    await state.update_data(
        category=category.title,
        product_variant=None,
        quantity=None,
        selected_category_slug=category.slug,
        selected_variant_slug=None,
        cake_weight=None,
    )
    await state.set_state(OrderStates.choosing_variant)

    if callback.message is not None:
        await callback.message.answer(
            ASK_VARIANT_TEXT,
            reply_markup=build_variant_keyboard(category),
        )


@router.callback_query(
    StateFilter(OrderStates.choosing_variant),
    F.data == BACK_TO_CATEGORIES_CALLBACK,
)
async def handle_back_to_categories(
    callback: CallbackQuery,
    state: FSMContext,
) -> None:
    """Return from variant selection to category selection.

    :param callback: Callback query from the back button.
    :type callback: CallbackQuery
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :returns: None.
    :rtype: None
    :side effects: Updates the current FSM state and sends category buttons.
    """

    await callback.answer()
    await state.update_data(
        category=None,
        product_variant=None,
        quantity=None,
        selected_variant_slug=None,
        cake_weight=None,
    )
    await state.set_state(OrderStates.choosing_category)

    if callback.message is not None:
        data = await state.get_data()
        await callback.message.answer(
            ASK_CATEGORY_TEXT,
            reply_markup=build_category_keyboard(len(_get_order_items(data))),
        )


@router.callback_query(
    StateFilter(OrderStates.choosing_variant),
    F.data.startswith(VARIANT_CALLBACK_PREFIX),
)
async def handle_variant(callback: CallbackQuery, state: FSMContext) -> None:
    """Save the selected product variant and continue the order flow.

    :param callback: Callback query with category and variant slugs.
    :type callback: CallbackQuery
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :returns: None.
    :rtype: None
    :side effects: Updates FSM data and sends the quantity step.
    """

    category_slug, variant_slug = _parse_variant_callback(callback.data)
    category = get_category(category_slug)
    if category is None:
        await callback.answer("Категория устарела. Выберите заново.", show_alert=True)
        return

    variant = get_variant(category, variant_slug)
    if variant is None:
        await callback.answer("Вариант устарел. Выберите заново.", show_alert=True)
        return

    await callback.answer()
    await state.update_data(
        category=category.title,
        product_variant=variant.title,
        quantity=None,
        selected_category_slug=category.slug,
        selected_variant_slug=variant.slug,
        cake_weight=None,
    )

    current_item_data = {
        "selected_category_slug": category.slug,
        "selected_variant_slug": variant.slug,
    }
    if _is_cake_order(current_item_data):
        await state.set_state(OrderStates.choosing_cake_weight)
        if callback.message is not None:
            await callback.message.answer(
                _get_cake_weight_step_text(current_item_data),
                reply_markup=build_cake_combo_keyboard(variant.slug),
            )
        return

    if _is_buuzy_category(category.slug):
        await state.set_state(OrderStates.choosing_buuzy_count)
        if callback.message is not None:
            await callback.message.answer(
                _get_quantity_prompt(category.slug, ""),
                reply_markup=build_buuzy_count_keyboard(category.slug),
            )
        return

    if _is_semi_finished_category(category.slug):
        await state.set_state(OrderStates.choosing_semi_finished_amount)
        if callback.message is not None:
            await callback.message.answer(
                _get_semi_finished_amount_prompt(variant.slug),
                reply_markup=build_semi_finished_amount_keyboard(variant.slug),
            )
        return

    await state.set_state(OrderStates.entering_quantity)
    if callback.message is not None:
        await callback.message.answer(
            _get_quantity_prompt(category.slug, ""),
            reply_markup=build_navigation_keyboard(),
        )


@router.callback_query(
    StateFilter(OrderStates.choosing_fulfillment),
    F.data.startswith(FULFILLMENT_CALLBACK_PREFIX),
)
async def handle_fulfillment(callback: CallbackQuery, state: FSMContext) -> None:
    """Save the delivery or pickup method and ask for quantity.

    :param callback: Callback query with the selected fulfillment method.
    :type callback: CallbackQuery
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :returns: None.
    :rtype: None
    :side effects: Updates FSM data and sends the quantity prompt.
    """

    fulfillment_value = _strip_prefix(callback.data, FULFILLMENT_CALLBACK_PREFIX)
    fulfillment_method = FULFILLMENT_METHODS.get(fulfillment_value)
    if fulfillment_method is None:
        await callback.answer(
            "Способ получения устарел. Выберите заново.",
            show_alert=True,
        )
        return

    data = await state.get_data()
    cart_quantity_error = _get_cart_fulfillment_error(data, fulfillment_method)
    if cart_quantity_error is not None:
        await callback.answer(
            "Позиция не проходит по минимуму. Подробности в сообщении ниже.",
            show_alert=True,
        )
        if callback.message is not None:
            await callback.message.answer(
                cart_quantity_error,
                reply_markup=build_open_cart_only_keyboard(
                    len(_get_order_items(data)),
                ),
            )
        return

    await callback.answer()
    delivery_address_type = (
        DELIVERY_ADDRESS_TYPES["door"]
        if fulfillment_method == FULFILLMENT_METHODS["delivery"]
        else ""
    )
    await state.update_data(
        fulfillment_method=fulfillment_method,
        address=None,
        cake_weight=None,
        delivery_address_type=delivery_address_type,
    )

    data = await state.get_data()
    category_slug = _get_selected_category_slug(data)
    if _get_order_items(data) and not category_slug:
        if await _should_return_to_preview(state):
            if not data.get("address"):
                await _ask_address_step_from_callback(
                    callback,
                    state,
                    fulfillment_method,
                    data,
                )
                return

            await _send_preview_from_callback(callback, state)
            return

        await _ask_address_step_from_callback(
            callback,
            state,
            fulfillment_method,
            data,
        )
        return

    if _is_cake_order(data):
        await state.set_state(OrderStates.choosing_cake_weight)
        if callback.message is not None:
            await callback.message.answer(
                _get_cake_weight_step_text(data),
                reply_markup=build_cake_combo_keyboard(
                    _get_selected_variant_slug(data)
                ),
            )
        return

    if await _should_return_to_preview(state):
        quantity_error = _get_existing_quantity_error(data, category_slug)
        if quantity_error is None:
            if not data.get("address"):
                await _ask_address_step_from_callback(
                    callback,
                    state,
                    fulfillment_method,
                    data,
                )
                return

            await _send_preview_from_callback(callback, state)
            return

        await state.set_state(OrderStates.entering_quantity)
        if callback.message is not None:
            await callback.message.answer(
                quantity_error,
                reply_markup=build_navigation_keyboard(),
            )
        return

    await state.set_state(OrderStates.entering_quantity)
    if callback.message is not None:
        await callback.message.answer(
            _get_quantity_prompt(category_slug, fulfillment_method),
            reply_markup=build_navigation_keyboard(),
        )


@router.callback_query(
    StateFilter(OrderStates.choosing_cake_weight),
    F.data.startswith(CAKE_COMBO_CALLBACK_PREFIX),
)
async def handle_cake_combo(callback: CallbackQuery, state: FSMContext) -> None:
    """Apply a preset cake weight and piece count from one inline button.

    :param callback: Callback query with variant, weight value, and count value.
    :type callback: CallbackQuery
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :returns: None.
    :rtype: None
    :side effects: Stores cake weight, quantity, and continues the order flow.
    """

    raw_payload = _strip_prefix(callback.data, CAKE_COMBO_CALLBACK_PREFIX)
    parts = raw_payload.split(":")
    if len(parts) != 3:
        await callback.answer(
            "Некорректный выбор. Обновите кнопки.",
            show_alert=True,
        )
        return

    variant_payload, weight_value, count_value = parts
    data = await state.get_data()
    selected_variant = _get_selected_variant_slug(data)
    if variant_payload != selected_variant:
        await callback.answer("Вариант устарел. Выберите заново.", show_alert=True)
        return

    if selected_variant not in (
        REGULAR_CAKE_VARIANT_SLUG,
        MINI_CAKE_VARIANT_SLUG,
    ):
        await callback.answer("Вариант устарел. Выберите заново.", show_alert=True)
        return

    cake_weight = _parse_cake_weight(weight_value, selected_variant)
    cake_count = _parse_cake_count(count_value)
    if cake_weight is None or cake_count is None:
        await callback.answer("Выбор устарел. Нажмите заново.", show_alert=True)
        return

    await callback.answer()
    await state.update_data(cake_weight=cake_weight)
    await _save_cake_quantity_from_callback(callback, state, cake_count)


@router.callback_query(
    StateFilter(OrderStates.choosing_cake_weight),
    F.data.startswith(CAKE_WEIGHT_CALLBACK_PREFIX),
)
async def handle_cake_weight(callback: CallbackQuery, state: FSMContext) -> None:
    """Handle manual cake weight entry or legacy weight-only preset callbacks.

    :param callback: Callback query with preset weight or manual input marker.
    :type callback: CallbackQuery
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :returns: None.
    :rtype: None
    :side effects: Stores selected cake weight or asks for manual weight.
    """

    weight_value = _strip_prefix(callback.data, CAKE_WEIGHT_CALLBACK_PREFIX)
    if weight_value == "manual":
        await callback.answer()
        await state.set_state(OrderStates.entering_cake_weight)
        if callback.message is not None:
            data = await state.get_data()
            await callback.message.answer(
                _get_manual_cake_weight_prompt(_get_selected_variant_slug(data)),
                reply_markup=build_navigation_keyboard(),
            )
        return

    data = await state.get_data()
    cake_weight = _parse_cake_weight(weight_value, _get_selected_variant_slug(data))
    if cake_weight is None:
        await callback.answer("Вес устарел. Выберите заново.", show_alert=True)
        return

    await callback.answer()
    await _ask_cake_count_from_callback(callback, state, cake_weight)


@router.message(StateFilter(OrderStates.entering_cake_weight))
async def handle_manual_cake_weight(message: Message, state: FSMContext) -> None:
    """Validate manually entered regular cake weight.

    :param message: Customer message with cake weight.
    :type message: Message
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :returns: None.
    :rtype: None
    :side effects: Stores cake weight or repeats the current question.
    """

    data = await state.get_data()
    cake_weight = _parse_cake_weight(message.text, _get_selected_variant_slug(data))
    if cake_weight is None:
        await message.answer(
            _get_manual_cake_weight_prompt(_get_selected_variant_slug(data))
        )
        return

    await _ask_cake_count(message, state, cake_weight)


@router.callback_query(
    StateFilter(OrderStates.choosing_cake_count),
    F.data.startswith(CAKE_COUNT_CALLBACK_PREFIX),
)
async def handle_cake_count(callback: CallbackQuery, state: FSMContext) -> None:
    """Save or request the regular cake count.

    :param callback: Callback query with preset count or manual input marker.
    :type callback: CallbackQuery
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :returns: None.
    :rtype: None
    :side effects: Stores selected cake count or asks for manual count.
    """

    count_value = _strip_prefix(callback.data, CAKE_COUNT_CALLBACK_PREFIX)
    if count_value == "manual":
        await callback.answer()
        await state.set_state(OrderStates.entering_cake_count)
        if callback.message is not None:
            await callback.message.answer(
                ASK_MANUAL_CAKE_COUNT_TEXT,
                reply_markup=build_navigation_keyboard(),
            )
        return

    cake_count = _parse_cake_count(count_value)
    if cake_count is None:
        await callback.answer("Количество устарело. Выберите заново.", show_alert=True)
        return

    await callback.answer()
    await _save_cake_quantity_from_callback(callback, state, cake_count)


@router.message(StateFilter(OrderStates.entering_cake_count))
async def handle_manual_cake_count(message: Message, state: FSMContext) -> None:
    """Validate manually entered regular cake count.

    :param message: Customer message with cake count.
    :type message: Message
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :returns: None.
    :rtype: None
    :side effects: Stores cake quantity or repeats the current question.
    """

    cake_count = _parse_cake_count(message.text)
    if cake_count is None:
        await message.answer(ASK_MANUAL_CAKE_COUNT_TEXT)
        return

    await _save_cake_quantity(message, state, cake_count)


@router.callback_query(
    StateFilter(OrderStates.choosing_buuzy_count),
    F.data.startswith(BUUZY_COUNT_CALLBACK_PREFIX),
)
async def handle_buuzy_count(callback: CallbackQuery, state: FSMContext) -> None:
    """Save or request the selected buuzy piece count.

    :param callback: Callback query with preset count or manual input marker.
    :type callback: CallbackQuery
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :returns: None.
    :rtype: None
    :side effects: Stores selected buuzy count or asks for manual count.
    """

    count_value = _strip_prefix(callback.data, BUUZY_COUNT_CALLBACK_PREFIX)
    if count_value == "manual":
        await callback.answer()
        await state.set_state(OrderStates.entering_quantity)
        if callback.message is not None:
            data = await state.get_data()
            await callback.message.answer(
                _get_manual_buuzy_count_prompt(_get_selected_category_slug(data)),
                reply_markup=build_navigation_keyboard(),
            )
        return

    data = await state.get_data()
    category_slug = _get_selected_category_slug(data)
    quantity = _parse_quantity(count_value, category_slug, "")
    if quantity is None:
        await callback.answer(
            _get_quantity_error_text(category_slug, ""),
            show_alert=True,
        )
        return

    await callback.answer()
    await state.update_data(quantity=quantity)
    await _add_current_item_and_show_cart_from_callback(callback, state)


@router.callback_query(
    StateFilter(OrderStates.choosing_semi_finished_amount),
    F.data.startswith(SEMI_FINISHED_AMOUNT_CALLBACK_PREFIX),
)
async def handle_semi_finished_amount(
    callback: CallbackQuery,
    state: FSMContext,
) -> None:
    """Save or request the selected semi-finished product amount.

    :param callback: Callback query with preset amount or manual input marker.
    :type callback: CallbackQuery
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :returns: None.
    :rtype: None
    :side effects: Stores selected amount or asks for manual input.
    """

    amount_value = _strip_prefix(
        callback.data,
        SEMI_FINISHED_AMOUNT_CALLBACK_PREFIX,
    )
    if amount_value == "manual":
        await callback.answer()
        await state.set_state(OrderStates.entering_quantity)
        if callback.message is not None:
            data = await state.get_data()
            await callback.message.answer(
                _get_manual_semi_finished_amount_prompt(
                    _get_selected_variant_slug(data)
                ),
                reply_markup=build_navigation_keyboard(),
            )
        return

    data = await state.get_data()
    category_slug = _get_selected_category_slug(data)
    variant_slug = _get_selected_variant_slug(data)
    quantity = _parse_quantity(amount_value, category_slug, "", variant_slug)
    if quantity is None:
        await callback.answer(
            _get_quantity_error_text(category_slug, "", variant_slug),
            show_alert=True,
        )
        return

    await callback.answer()
    await state.update_data(quantity=quantity)
    await _add_current_item_and_show_cart_from_callback(callback, state)


@router.message(StateFilter(OrderStates.entering_quantity))
async def handle_quantity(message: Message, state: FSMContext) -> None:
    """Validate and save the requested item quantity.

    :param message: Customer message with quantity text.
    :type message: Message
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :returns: None.
    :rtype: None
    :side effects: Updates FSM data or repeats the current question on error.
    """

    data = await state.get_data()
    category_slug = _get_selected_category_slug(data)
    fulfillment_method = _get_fulfillment_method(data)
    variant_slug = _get_selected_variant_slug(data)
    quantity = _parse_quantity(
        message.text,
        category_slug,
        fulfillment_method,
        variant_slug,
    )
    if quantity is None:
        await message.answer(
            _get_quantity_error_text(category_slug, fulfillment_method, variant_slug)
        )
        return

    await state.update_data(quantity=quantity)
    if await _should_return_to_preview(state):
        if not data.get("address"):
            await state.set_state(OrderStates.entering_address)
            await message.answer(
                _get_address_prompt(fulfillment_method),
                reply_markup=_get_address_keyboard(
                    fulfillment_method,
                    message.from_user.id if message.from_user is not None else 0,
                ),
            )
            return

        await _send_preview(message, state)
        return

    await _add_current_item_and_show_cart(message, state)


@router.callback_query(
    StateFilter(OrderStates.quick_checkout, OrderStates.reviewing_cart),
    F.data == ADD_MORE_ITEM_CALLBACK,
)
async def handle_add_more_item(callback: CallbackQuery, state: FSMContext) -> None:
    """Return from the cart to category selection for one more product.

    :param callback: Callback query from the add-more cart button.
    :type callback: CallbackQuery
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :returns: None.
    :rtype: None
    :side effects: Clears the current item draft and asks for a category.
    """

    await callback.answer()
    await _clear_current_item_fields(state)
    await state.set_state(OrderStates.choosing_category)
    if callback.message is not None:
        data = await state.get_data()
        await callback.message.answer(
            ASK_CATEGORY_TEXT,
            reply_markup=build_category_keyboard(len(_get_order_items(data))),
        )


@router.callback_query(
    StateFilter(
        OrderStates.choosing_category,
        OrderStates.choosing_fulfillment,
        OrderStates.preview,
    ),
    F.data == OPEN_CART_CALLBACK,
)
async def handle_open_cart(callback: CallbackQuery, state: FSMContext) -> None:
    """Show the current cart from category, fulfillment, or preview steps.

    :param callback: Callback query from an open-cart inline button.
    :type callback: CallbackQuery
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :returns: None.
    :rtype: None
    :side effects: Moves to cart review state when the cart is not empty.
    """

    data = await state.get_data()
    items = _get_order_items(data)
    if not items:
        await callback.answer("🛒 Корзина пока пустая.", show_alert=True)
        return

    await callback.answer()
    await state.set_state(OrderStates.reviewing_cart)
    if callback.message is not None:
        await callback.message.answer(
            build_cart_preview(items),
            reply_markup=build_cart_keyboard(len(items)),
        )


@router.callback_query(
    StateFilter(OrderStates.quick_checkout, OrderStates.reviewing_cart),
    F.data == CHECKOUT_ORDER_CALLBACK,
)
async def handle_checkout_order(callback: CallbackQuery, state: FSMContext) -> None:
    """Continue from cart review to common order details.

    :param callback: Callback query from the checkout cart button.
    :type callback: CallbackQuery
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :returns: None.
    :rtype: None
    :side effects: Moves the customer to address or pickup-point selection.
    """

    data = await state.get_data()
    if not _get_order_items(data):
        await callback.answer("Корзина пустая. Добавьте товар.", show_alert=True)
        return

    fulfillment_method = _get_fulfillment_method(data)
    if not fulfillment_method:
        await callback.answer()
        await state.set_state(OrderStates.choosing_fulfillment)
        if callback.message is not None:
            await callback.message.answer(
                ASK_FULFILLMENT_TEXT,
                reply_markup=build_fulfillment_keyboard(),
            )
        return

    await callback.answer()
    await _ask_address_step_from_callback(
        callback,
        state,
        fulfillment_method,
        data,
    )


@router.callback_query(
    StateFilter(OrderStates.reviewing_cart),
    F.data == CLEAR_CART_CALLBACK,
)
async def handle_clear_cart(callback: CallbackQuery, state: FSMContext) -> None:
    """Clear all selected products and restart item selection.

    :param callback: Callback query from the clear-cart button.
    :type callback: CallbackQuery
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :returns: None.
    :rtype: None
    :side effects: Empties the cart and sends category buttons.
    """

    await callback.answer("Корзина очищена.")
    await state.update_data(
        items=[],
        fulfillment_method=None,
        delivery_address_type=None,
        address=None,
        delivery_time=None,
        phone=None,
        comment=None,
    )
    await _clear_current_item_fields(state)
    await state.set_state(OrderStates.choosing_category)
    if callback.message is not None:
        await callback.message.answer(
            ASK_CATEGORY_TEXT,
            reply_markup=build_category_keyboard(),
        )


@router.callback_query(
    StateFilter(OrderStates.reviewing_cart),
    F.data.startswith(REMOVE_CART_ITEM_CALLBACK_PREFIX),
)
async def handle_remove_cart_item(
    callback: CallbackQuery,
    state: FSMContext,
) -> None:
    """Remove a single product position from the cart by its displayed index.

    :param callback: Callback query from one of the remove-item cart buttons.
    :type callback: CallbackQuery
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :returns: None.
    :rtype: None
    :side effects: Updates cart items and refreshes cart or categories screen.
    """

    data = await state.get_data()
    items = _get_order_items(data)
    display_index_raw = _strip_prefix(
        callback.data,
        REMOVE_CART_ITEM_CALLBACK_PREFIX,
    )
    if not display_index_raw.isdigit():
        await callback.answer("Некорректная позиция.", show_alert=True)
        return

    display_index = int(display_index_raw)
    item_index = display_index - 1
    if item_index < 0 or item_index >= len(items):
        await callback.answer("Позиция уже изменена. Обновите корзину.", show_alert=True)
        return

    removed_item = items.pop(item_index)
    await state.update_data(items=[item.to_fsm_data() for item in items])
    await _clear_current_item_fields(state)
    await callback.answer(
        f"Удалено: {removed_item.product_variant}",
    )

    if callback.message is None:
        return

    if not items:
        await state.update_data(
            fulfillment_method=None,
            delivery_address_type=None,
            address=None,
            delivery_time=None,
            phone=None,
            comment=None,
        )
        await state.set_state(OrderStates.choosing_category)
        await _edit_or_answer_callback_message(
            callback,
            "🛒 Корзина теперь пустая. Выберите товар заново.",
            reply_markup=build_category_keyboard(),
        )
        return

    await state.set_state(OrderStates.reviewing_cart)
    await _edit_or_answer_callback_message(
        callback,
        build_cart_preview(items),
        reply_markup=build_cart_keyboard(len(items)),
    )


@router.callback_query(
    StateFilter(
        OrderStates.choosing_fulfillment,
        OrderStates.entering_address,
    ),
    F.data.startswith(PICKUP_POINT_CALLBACK_PREFIX),
)
async def handle_pickup_point(callback: CallbackQuery, state: FSMContext) -> None:
    """Save the selected pickup point and continue the order flow.

    :param callback: Callback query with the pickup point identifier.
    :type callback: CallbackQuery
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :returns: None.
    :rtype: None
    :side effects: Stores the selected pickup point and asks for order time.
    """

    pickup_point_key = _strip_prefix(callback.data, PICKUP_POINT_CALLBACK_PREFIX)
    pickup_point = PICKUP_POINTS.get(pickup_point_key)
    if pickup_point is None:
        await callback.answer(
            "Точка самовывоза устарела. Выберите заново.",
            show_alert=True,
        )
        return

    await callback.answer()
    await state.update_data(
        fulfillment_method=FULFILLMENT_METHODS["pickup"],
        delivery_address_type="",
        address=pickup_point,
    )
    if await _should_return_to_preview(state):
        await _send_preview_from_callback(callback, state)
        return

    await state.set_state(OrderStates.choosing_delivery_slot)
    if callback.message is not None:
        await callback.message.answer(
            ASK_DELIVERY_SLOT_TEXT,
            reply_markup=build_delivery_slot_keyboard(),
        )


@router.message(StateFilter(OrderStates.entering_address))
async def handle_address(message: Message, state: FSMContext) -> None:
    """Validate and save the delivery address or pickup note.

    :param message: Customer message with address text.
    :type message: Message
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :returns: None.
    :rtype: None
    :side effects: Updates FSM data or repeats the current question on error.
    """

    address = normalize_required_text(message.text)
    if address is None:
        await message.answer("Адрес не должен быть пустым.")
        return

    data = await state.get_data()
    delivery_address_type = _get_delivery_address_type(data)
    fulfillment_method = _get_fulfillment_method(data)
    if (
        fulfillment_method == FULFILLMENT_METHODS["delivery"]
        and delivery_address_type
    ):
        address = f"{delivery_address_type}: {address}"

    await state.update_data(address=address)
    if await _should_return_to_preview(state):
        await _send_preview(message, state)
        return

    await state.set_state(OrderStates.choosing_delivery_slot)
    await message.answer(
        ASK_DELIVERY_SLOT_TEXT,
        reply_markup=build_delivery_slot_keyboard(),
    )


@router.callback_query(
    StateFilter(OrderStates.entering_address),
    F.data == USE_LAST_ADDRESS_CALLBACK,
)
async def handle_use_last_address(callback: CallbackQuery, state: FSMContext) -> None:
    """Reuse the customer's last saved address and skip manual input.

    :param callback: Callback query from the quick-profile address button.
    :type callback: CallbackQuery
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :returns: None.
    :rtype: None
    :side effects: Saves address from profile and moves to delivery slot step.
    """

    profile = get_recent_profile(callback.from_user.id)
    address = normalize_required_text(profile.address if profile else None)
    if address is None:
        await callback.answer("Нет сохранённого адреса.", show_alert=True)
        return

    await callback.answer()
    await state.update_data(address=address)
    if await _should_return_to_preview(state):
        await _send_preview_from_callback(callback, state)
        return

    await state.set_state(OrderStates.choosing_delivery_slot)
    await _answer_callback_message(
        callback,
        ASK_DELIVERY_SLOT_TEXT,
        build_delivery_slot_keyboard(),
    )


@router.callback_query(
    StateFilter(OrderStates.choosing_delivery_slot),
    F.data.startswith(DELIVERY_SLOT_CALLBACK_PREFIX),
)
async def handle_delivery_slot(callback: CallbackQuery, state: FSMContext) -> None:
    """Save or request the combined delivery date-time slot.

    :param callback: Callback query with preset slot or manual input marker.
    :type callback: CallbackQuery
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :returns: None.
    :rtype: None
    :side effects: Stores selected slot or asks for manual date-time input.
    """

    slot_value = _strip_prefix(callback.data, DELIVERY_SLOT_CALLBACK_PREFIX)
    if slot_value == "manual":
        await callback.answer()
        await state.set_state(OrderStates.entering_delivery_slot)
        if callback.message is not None:
            await callback.message.answer(
                ASK_MANUAL_DELIVERY_SLOT_TEXT,
                reply_markup=build_navigation_keyboard(),
            )
        return

    date_value, separator, time_window = slot_value.partition("|")
    if separator != "|" or time_window not in DELIVERY_TIME_WINDOWS:
        await callback.answer("Слот устарел. Выберите заново.", show_alert=True)
        return

    delivery_date = _format_delivery_date_option(date_value)
    if delivery_date is None:
        await callback.answer("Дата устарела. Выберите заново.", show_alert=True)
        return

    await callback.answer()
    await _save_delivery_time_from_callback(
        callback,
        state,
        _format_delivery_time(delivery_date, time_window),
    )


@router.message(StateFilter(OrderStates.entering_delivery_slot))
async def handle_manual_delivery_slot(message: Message, state: FSMContext) -> None:
    """Validate and save manually entered delivery date and time.

    :param message: Customer message with delivery date-time text.
    :type message: Message
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :returns: None.
    :rtype: None
    :side effects: Updates FSM data or repeats the current question on error.
    """

    delivery_time = normalize_required_text(message.text)
    if delivery_time is None:
        await message.answer(ASK_MANUAL_DELIVERY_SLOT_TEXT)
        return

    await state.update_data(delivery_time=delivery_time)
    if await _should_return_to_preview(state):
        await _send_preview(message, state)
        return

    await _ask_phone(message, state)


@router.message(StateFilter(OrderStates.entering_phone), F.contact)
async def handle_phone_contact(message: Message, state: FSMContext) -> None:
    """Validate and save the customer's shared Telegram contact.

    :param message: Customer message with a shared contact.
    :type message: Message
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :returns: None.
    :rtype: None
    :side effects: Updates FSM data or repeats the current question on error.
    """

    if message.contact is None:
        await message.answer(PHONE_ERROR_TEXT, reply_markup=build_phone_keyboard())
        return

    phone = normalize_phone(message.contact.phone_number)
    if phone is None:
        await message.answer(PHONE_ERROR_TEXT, reply_markup=build_phone_keyboard())
        return

    await _save_phone_and_continue(message, state, phone)


@router.callback_query(
    StateFilter(OrderStates.entering_phone),
    F.data == USE_LAST_PHONE_CALLBACK,
)
async def handle_use_last_phone(callback: CallbackQuery, state: FSMContext) -> None:
    """Reuse the customer's last saved phone and skip manual input.

    :param callback: Callback query from the quick-profile phone button.
    :type callback: CallbackQuery
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :returns: None.
    :rtype: None
    :side effects: Saves normalized phone from profile and moves to preview.
    """

    profile = get_recent_profile(callback.from_user.id)
    phone = normalize_phone(profile.phone if profile else None)
    if phone is None:
        await callback.answer("Нет сохранённого телефона.", show_alert=True)
        return

    await callback.answer()
    await _save_phone_and_continue_from_callback(callback, state, phone)


@router.message(StateFilter(OrderStates.entering_phone))
async def handle_phone(message: Message, state: FSMContext) -> None:
    """Validate and save the customer's manually entered phone number.

    :param message: Customer message with phone text.
    :type message: Message
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :returns: None.
    :rtype: None
    :side effects: Updates FSM data or repeats the current question on error.
    """

    phone = normalize_phone(message.text)
    if phone is None:
        await message.answer(PHONE_ERROR_TEXT, reply_markup=build_phone_keyboard())
        return

    await _save_phone_and_continue(message, state, phone)


@router.message(StateFilter(OrderStates.entering_comment))
async def handle_comment(message: Message, state: FSMContext) -> None:
    """Save an optional customer comment and show the order preview.

    :param message: Customer message with optional comment text.
    :type message: Message
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :returns: None.
    :rtype: None
    :side effects: Updates FSM data and sends the order preview.
    """

    await state.update_data(comment=normalize_optional_text(message.text))
    await _send_preview(message, state)


@router.callback_query(
    StateFilter(OrderStates.entering_comment),
    F.data == SKIP_COMMENT_CALLBACK,
)
async def handle_skip_comment(callback: CallbackQuery, state: FSMContext) -> None:
    """Skip the optional comment and show the order preview.

    :param callback: Callback query from the skip comment button.
    :type callback: CallbackQuery
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :returns: None.
    :rtype: None
    :side effects: Clears the comment field and sends the order preview.
    """

    await callback.answer()
    await state.update_data(comment=None)
    await _send_preview_from_callback(callback, state)


@router.callback_query(
    StateFilter(OrderStates.preview),
    F.data == CONFIRM_ORDER_CALLBACK,
)
async def handle_confirm_order(
    callback: CallbackQuery,
    state: FSMContext,
    bot: Bot,
    config: AppConfig,
) -> None:
    """Confirm the order and close the editable draft state.

    :param callback: Callback query from the confirm button.
    :type callback: CallbackQuery
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :param bot: Configured aiogram bot instance used to notify the manager.
    :type bot: Bot
    :param config: Parsed application configuration with manager chat ID.
    :type config: AppConfig
    :returns: None.
    :rtype: None
    :side effects: Sends the manager notification and clears FSM state after a
        successful send so old edit buttons no longer mutate data.
    """

    order = _build_order_from_data(await state.get_data())
    if not order.is_complete():
        await callback.answer("В заказе не хватает данных.", show_alert=True)
        return
    cart_quantity_error = _get_cart_fulfillment_error(
        await state.get_data(),
        order.fulfillment_method or "",
    )
    if cart_quantity_error is not None:
        await callback.answer(
            "Позиция не проходит по минимуму. Подробности в сообщении ниже.",
            show_alert=True,
        )
        if callback.message is not None:
            order_data = await state.get_data()
            await callback.message.answer(
                cart_quantity_error,
                reply_markup=build_open_cart_only_keyboard(
                    len(_get_order_items(order_data)),
                ),
            )
        return

    try:
        await send_order_to_manager(bot, config.bot.manager_chat_id, order)
    except TelegramAPIError:
        logger.exception(
            "Failed to send order to manager for telegram_id=%s",
            order.telegram_id,
        )
        await callback.answer()
        if callback.message is not None:
            await callback.message.answer(
                f"{TECHNICAL_ERROR_TEXT} Данные не потерялись, "
                "попробуйте подтвердить еще раз."
            )
        return

    logger.info("Order confirmed and sent for telegram_id=%s", order.telegram_id)
    await callback.answer()
    save_recent_profile(order.telegram_id, order.address, order.phone)
    await state.clear()
    if callback.message is not None:
        await callback.message.answer(
            "✅ <b>Заказ принят!</b> Бабушка получила заявку.\n\n"
            "🧺 <i>Хотите оформить ещё один заказ?</i>",
            reply_markup=build_start_order_keyboard(),
        )


@router.callback_query(
    StateFilter(OrderStates.preview),
    F.data == EDIT_ORDER_CALLBACK,
)
async def handle_edit_order(callback: CallbackQuery, state: FSMContext) -> None:
    """Open the menu for choosing a single order field to edit.

    :param callback: Callback query from the edit button.
    :type callback: CallbackQuery
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :returns: None.
    :rtype: None
    :side effects: Moves the customer to edit-field selection state.
    """

    await callback.answer()
    data = await state.get_data()
    if data.get("compact_preview"):
        await _send_preview_from_callback(callback, state)
        return

    await state.set_state(OrderStates.choosing_edit_field)

    if callback.message is not None:
        await callback.message.answer(
            "Что исправить?",
            reply_markup=build_edit_field_keyboard(),
        )


@router.callback_query(F.data == CANCEL_ORDER_CALLBACK)
async def handle_cancel_order(callback: CallbackQuery, state: FSMContext) -> None:
    """Cancel the current draft and clear order data.

    :param callback: Callback query from the cancel button.
    :type callback: CallbackQuery
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :returns: None.
    :rtype: None
    :side effects: Clears FSM data and sends a cancellation message.
    """

    await callback.answer()
    await state.clear()
    logger.info("Order cancelled by button for telegram_id=%s", callback.from_user.id)

    if callback.message is not None:
        await callback.message.answer(
            CANCELLED_TEXT,
            reply_markup=build_start_order_keyboard(),
        )


@router.callback_query(
    StateFilter(OrderStates.choosing_edit_field),
    F.data.startswith(EDIT_FIELD_CALLBACK_PREFIX),
)
async def handle_edit_field(callback: CallbackQuery, state: FSMContext) -> None:
    """Route the customer to the selected field editing step.

    :param callback: Callback query with the editable field name.
    :type callback: CallbackQuery
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :returns: None.
    :rtype: None
    :side effects: Sets edit mode and asks only the selected field question.
    """

    await callback.answer()
    field_name = _strip_prefix(callback.data, EDIT_FIELD_CALLBACK_PREFIX)

    if field_name == "back":
        await _send_preview_from_callback(callback, state)
        return

    await state.update_data(return_to_preview=True)

    if field_name == "category":
        await state.set_state(OrderStates.choosing_category)
        if callback.message is not None:
            data = await state.get_data()
            await callback.message.answer(
                ASK_CATEGORY_TEXT,
                reply_markup=build_category_keyboard(len(_get_order_items(data))),
            )
        return

    if field_name == "product_variant":
        await _ask_variant_for_existing_category(callback, state)
        return

    if field_name == "fulfillment_method":
        await state.set_state(OrderStates.choosing_fulfillment)
        if callback.message is not None:
            await callback.message.answer(
                ASK_FULFILLMENT_TEXT,
                reply_markup=build_fulfillment_keyboard(),
            )
        return

    if field_name == "quantity":
        data = await state.get_data()
        if _is_cake_order(data):
            await state.set_state(OrderStates.choosing_cake_weight)
            if callback.message is not None:
                await callback.message.answer(
                    _get_cake_weight_step_text(data),
                    reply_markup=build_cake_combo_keyboard(
                        _get_selected_variant_slug(data)
                    ),
                )
            return

        await state.set_state(OrderStates.entering_quantity)
        if callback.message is not None:
            await callback.message.answer(
                _get_quantity_prompt(
                    _get_selected_category_slug(data),
                    _get_fulfillment_method(data),
                ),
                reply_markup=build_navigation_keyboard(),
            )
        return

    field_states: dict[str, tuple[State, str]] = {
        "comment": (OrderStates.entering_comment, ASK_COMMENT_TEXT),
    }
    if field_name == "phone":
        await _ask_phone_from_callback(callback, state)
        return

    if field_name == "delivery_time":
        await state.set_state(OrderStates.choosing_delivery_slot)
        if callback.message is not None:
            await callback.message.answer(
                ASK_DELIVERY_SLOT_TEXT,
                reply_markup=build_delivery_slot_keyboard(),
            )
        return

    if field_name == "address":
        data = await state.get_data()
        await _ask_address_step_from_callback(
            callback,
            state,
            _get_fulfillment_method(data),
            data,
        )
        return

    next_step = field_states.get(field_name)
    if next_step is None:
        await callback.answer("Поле устарело. Выберите заново.", show_alert=True)
        return

    next_state, text = next_step
    await state.set_state(next_state)
    if callback.message is not None:
        if field_name == "comment":
            await callback.message.answer(text, reply_markup=build_comment_keyboard())
        else:
            await callback.message.answer(
                text,
                reply_markup=build_navigation_keyboard(),
            )


@router.callback_query(F.data == BACK_ORDER_CALLBACK)
async def handle_back_order(callback: CallbackQuery, state: FSMContext) -> None:
    """Move the customer one step back inside the active order flow.

    :param callback: Callback query from the common back button.
    :type callback: CallbackQuery
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :returns: None.
    :rtype: None
    :side effects: Updates FSM state and sends the previous step prompt.
    """

    await callback.answer()
    current_state = await state.get_state()

    if current_state == OrderStates.choosing_fulfillment.state:
        data = await state.get_data()
        if _get_order_items(data) and not _get_selected_category_slug(data):
            await state.set_state(OrderStates.reviewing_cart)
            await _answer_callback_message(
                callback,
                build_cart_preview(_get_order_items(data)),
                build_cart_keyboard(len(_get_order_items(data))),
            )
            return

        await _ask_variant_for_existing_category(callback, state)
        return

    if current_state == OrderStates.choosing_cake_weight.state:
        await _ask_variant_for_existing_category(callback, state)
        return

    if current_state == OrderStates.entering_cake_weight.state:
        data = await state.get_data()
        await state.set_state(OrderStates.choosing_cake_weight)
        await _answer_callback_message(
            callback,
            _get_cake_weight_step_text(data),
            build_cake_combo_keyboard(_get_selected_variant_slug(data)),
        )
        return

    if current_state == OrderStates.choosing_cake_count.state:
        data = await state.get_data()
        await state.set_state(OrderStates.choosing_cake_weight)
        await _answer_callback_message(
            callback,
            _get_cake_weight_step_text(data),
            build_cake_combo_keyboard(_get_selected_variant_slug(data)),
        )
        return

    if current_state == OrderStates.entering_cake_count.state:
        await state.set_state(OrderStates.choosing_cake_count)
        await _answer_callback_message(
            callback,
            ASK_CAKE_COUNT_TEXT,
            build_cake_count_keyboard(),
        )
        return

    if current_state == OrderStates.choosing_buuzy_count.state:
        await _ask_variant_for_existing_category(callback, state)
        return

    if current_state == OrderStates.choosing_semi_finished_amount.state:
        await _ask_variant_for_existing_category(callback, state)
        return

    if current_state == OrderStates.entering_quantity.state:
        data = await state.get_data()
        category_slug = _get_selected_category_slug(data)
        if _is_buuzy_category(category_slug):
            await state.set_state(OrderStates.choosing_buuzy_count)
            await _answer_callback_message(
                callback,
                _get_quantity_prompt(category_slug, ""),
                build_buuzy_count_keyboard(category_slug),
            )
            return

        variant_slug = _get_selected_variant_slug(data)
        if _is_semi_finished_category(category_slug):
            await state.set_state(OrderStates.choosing_semi_finished_amount)
            await _answer_callback_message(
                callback,
                _get_semi_finished_amount_prompt(variant_slug),
                build_semi_finished_amount_keyboard(variant_slug),
            )
            return

        await _ask_variant_for_existing_category(callback, state)
        return

    if current_state == OrderStates.entering_address.state:
        data = await state.get_data()
        if _get_fulfillment_method(data) == FULFILLMENT_METHODS["delivery"]:
            await state.set_state(OrderStates.choosing_fulfillment)
            await _answer_callback_message(
                callback,
                ASK_FULFILLMENT_TEXT,
                build_fulfillment_keyboard(),
            )
            return

        await state.set_state(OrderStates.reviewing_cart)
        await _answer_callback_message(
            callback,
            build_cart_preview(_get_order_items(data)),
            build_cart_keyboard(len(_get_order_items(data))),
        )
        return

    if current_state == OrderStates.choosing_delivery_slot.state:
        data = await state.get_data()
        if _get_fulfillment_method(data) == FULFILLMENT_METHODS["pickup"]:
            await state.set_state(OrderStates.choosing_fulfillment)
            await _answer_callback_message(
                callback,
                ASK_FULFILLMENT_TEXT,
                build_fulfillment_keyboard(),
            )
            return

        await state.set_state(OrderStates.entering_address)
        await _answer_callback_message(
            callback,
            _get_address_prompt(
                _get_fulfillment_method(data),
                _get_delivery_address_type(data),
            ),
            _get_address_keyboard(
                _get_fulfillment_method(data),
                callback.from_user.id,
            ),
        )
        return

    if current_state == OrderStates.entering_delivery_slot.state:
        await state.set_state(OrderStates.choosing_delivery_slot)
        await _answer_callback_message(
            callback,
            ASK_DELIVERY_SLOT_TEXT,
            build_delivery_slot_keyboard(),
        )
        return

    if current_state == OrderStates.entering_phone.state:
        await state.set_state(OrderStates.choosing_delivery_slot)
        await _answer_callback_message(
            callback,
            ASK_DELIVERY_SLOT_TEXT,
            build_delivery_slot_keyboard(),
        )
        return

    if current_state == OrderStates.entering_comment.state:
        await state.set_state(OrderStates.entering_phone)
        await _answer_callback_message(
            callback,
            ASK_PHONE_TEXT,
            build_phone_keyboard(),
        )
        return

    await callback.answer(STALE_ACTION_TEXT, show_alert=True)


@router.message(
    StateFilter(
        OrderStates.choosing_category,
        OrderStates.choosing_variant,
        OrderStates.choosing_fulfillment,
        OrderStates.choosing_delivery_slot,
        OrderStates.choosing_cake_weight,
        OrderStates.choosing_cake_count,
        OrderStates.choosing_buuzy_count,
        OrderStates.choosing_semi_finished_amount,
        OrderStates.quick_checkout,
        OrderStates.reviewing_cart,
        OrderStates.preview,
        OrderStates.choosing_edit_field,
    ),
    F.text,
)
async def handle_text_in_button_step(message: Message) -> None:
    """Ask the customer to use buttons on button-only order steps.

    :param message: Incoming customer text in a button-only state.
    :type message: Message
    :returns: None.
    :rtype: None
    :side effects: Sends a short instruction without clearing order data.
    """

    await message.answer(BUTTON_ONLY_TEXT)


@router.message(
    StateFilter(
        OrderStates.choosing_category,
        OrderStates.choosing_variant,
        OrderStates.choosing_fulfillment,
        OrderStates.choosing_delivery_slot,
        OrderStates.choosing_cake_weight,
        OrderStates.choosing_cake_count,
        OrderStates.choosing_buuzy_count,
        OrderStates.choosing_semi_finished_amount,
        OrderStates.quick_checkout,
        OrderStates.reviewing_cart,
        OrderStates.preview,
        OrderStates.choosing_edit_field,
    )
)
async def handle_non_text_in_button_step(message: Message) -> None:
    """Ask the customer to use buttons after non-text input in button states.

    :param message: Incoming non-text customer message in a button-only state.
    :type message: Message
    :returns: None.
    :rtype: None
    :side effects: Sends a short instruction without clearing order data.
    """

    await message.answer(BUTTON_ONLY_TEXT)


@router.message(F.text.startswith("/"))
async def handle_unknown_command(message: Message) -> None:
    """Answer commands that are not supported by the bot.

    :param message: Incoming Telegram message with an unknown command.
    :type message: Message
    :returns: None.
    :rtype: None
    :side effects: Sends a short help message without exposing internals.
    """

    await message.answer(
        UNKNOWN_COMMAND_TEXT,
        reply_markup=build_start_order_keyboard(),
    )


@router.message(StateFilter(None), F.text)
async def handle_random_message(message: Message) -> None:
    """Protect the bot from random messages outside an active order flow.

    :param message: Incoming free text while no FSM state is active.
    :type message: Message
    :returns: None.
    :rtype: None
    :side effects: Sends a short prompt with the order start button.
    """

    await message.answer(
        RANDOM_MESSAGE_TEXT,
        reply_markup=build_start_order_keyboard(),
    )


@router.message(StateFilter(None))
async def handle_random_non_text_message(message: Message) -> None:
    """Protect the bot from non-text messages outside an active order flow.

    :param message: Incoming non-text message while no FSM state is active.
    :type message: Message
    :returns: None.
    :rtype: None
    :side effects: Sends a short prompt with the order start button.
    """

    await message.answer(
        "Для заказа нажмите кнопку ниже. Фото и файлы здесь не нужны.",
        reply_markup=build_start_order_keyboard(),
    )


@router.callback_query(
    StateFilter(None),
    F.data.func(
        lambda value: isinstance(value, str)
        and (value.startswith("order:") or value.startswith("catalog:"))
    ),
)
async def handle_stale_callback(callback: CallbackQuery) -> None:
    """Answer callbacks from already completed, cancelled, or stale orders.

    :param callback: Callback query from an inactive order keyboard.
    :type callback: CallbackQuery
    :returns: None.
    :rtype: None
    :side effects: Shows a Telegram alert without mutating order data.
    """

    await callback.answer(STALE_ACTION_TEXT, show_alert=True)


@router.callback_query(
    F.data.func(
        lambda value: isinstance(value, str)
        and (value.startswith("order:") or value.startswith("catalog:"))
    ),
)
async def handle_unexpected_order_callback(callback: CallbackQuery) -> None:
    """Answer order callbacks that do not match the current FSM state.

    :param callback: Callback query from an old or wrong-step keyboard.
    :type callback: CallbackQuery
    :returns: None.
    :rtype: None
    :side effects: Shows a Telegram alert without changing the order draft.
    """

    await callback.answer(
        "Это действие сейчас недоступно. Используйте последнюю кнопку.",
        show_alert=True,
    )


@router.errors()
async def handle_order_error(event: ErrorEvent) -> None:
    """Log unexpected scenario errors without exposing internals to users.

    :param event: aiogram error event with update and exception details.
    :type event: ErrorEvent
    :returns: None.
    :rtype: None
    :side effects: Writes the exception to application logs and sends a generic
        technical-error message when a chat is available.
    """

    callback_query = event.update.callback_query
    if (
        callback_query is not None
        and isinstance(event.exception, TelegramBadRequest)
        and _is_expired_callback_query_error(event.exception)
    ):
        logger.info(
            "Ignored expired callback query error for telegram_id=%s",
            (
                callback_query.from_user.id
                if callback_query.from_user is not None
                else None
            ),
        )
        return

    logger.exception("Unhandled order scenario error", exc_info=event.exception)
    if event.update.message is not None:
        await event.update.message.answer(TECHNICAL_ERROR_TEXT)
        return

    if callback_query is not None:
        try:
            await callback_query.answer(
                TECHNICAL_ERROR_TEXT,
                show_alert=True,
            )
        except TelegramBadRequest as error:
            if not _is_expired_callback_query_error(error):
                raise
            logger.info(
                "Skipped expired callback answer in error handler "
                "telegram_id=%s",
                (
                    callback_query.from_user.id
                    if callback_query.from_user is not None
                    else None
                ),
            )


async def _ask_variant_for_existing_category(
    callback: CallbackQuery,
    state: FSMContext,
) -> None:
    """Ask for a variant while editing an order with an existing category.

    :param callback: Callback query from the edit-field menu.
    :type callback: CallbackQuery
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :returns: None.
    :rtype: None
    :side effects: Sends variant buttons or falls back to category selection.
    """

    data = await state.get_data()
    category_slug = str(data.get("selected_category_slug") or "")
    category = get_category(category_slug)
    if category is None:
        await state.set_state(OrderStates.choosing_category)
        if callback.message is not None:
            data = await state.get_data()
            await callback.message.answer(
                ASK_CATEGORY_TEXT,
                reply_markup=build_category_keyboard(len(_get_order_items(data))),
            )
        return

    await state.set_state(OrderStates.choosing_variant)
    if callback.message is not None:
        await callback.message.answer(
            ASK_VARIANT_TEXT,
            reply_markup=build_variant_keyboard(category),
        )


async def _answer_callback_message(
    callback: CallbackQuery,
    text: str,
    reply_markup: (
        InlineKeyboardMarkup | ReplyKeyboardMarkup | ReplyKeyboardRemove | None
    ) = None,
) -> None:
    """Send a message to the chat attached to a callback query.

    :param callback: Callback query whose message chat receives the response.
    :type callback: CallbackQuery
    :param text: Text to send.
    :type text: str
    :param reply_markup: Optional keyboard for the response.
    :type reply_markup: InlineKeyboardMarkup | ReplyKeyboardMarkup |
        ReplyKeyboardRemove | None
    :returns: None.
    :rtype: None
    :side effects: Sends a Telegram message when callback message is present.
    """

    if callback.message is not None:
        await callback.message.answer(text, reply_markup=reply_markup)


async def _edit_or_answer_callback_message(
    callback: CallbackQuery,
    text: str,
    reply_markup: (
        InlineKeyboardMarkup | ReplyKeyboardMarkup | ReplyKeyboardRemove | None
    ) = None,
) -> None:
    """Edit callback message when possible, otherwise send a new one.

    :param callback: Callback query whose message should be updated.
    :type callback: CallbackQuery
    :param text: Target text to display.
    :type text: str
    :param reply_markup: Optional keyboard for the edited or fallback message.
    :type reply_markup: InlineKeyboardMarkup | ReplyKeyboardMarkup |
        ReplyKeyboardRemove | None
    :returns: None.
    :rtype: None
    :side effects: Updates existing callback message or sends a fallback message.
    """

    if callback.message is None:
        return

    try:
        await callback.message.edit_text(text, reply_markup=reply_markup)
        return
    except TelegramBadRequest:
        await callback.message.answer(text, reply_markup=reply_markup)


async def _ask_address_step_from_callback(
    callback: CallbackQuery,
    state: FSMContext,
    fulfillment_method: str,
    data: dict[str, Any],
) -> None:
    """Ask for delivery address or pickup point selection.

    :param callback: Callback query whose message chat receives the prompt.
    :type callback: CallbackQuery
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :param fulfillment_method: Human-readable delivery or pickup method.
    :type fulfillment_method: str
    :param data: Current FSM data used to read saved destination type.
    :type data: dict[str, Any]
    :returns: None.
    :rtype: None
    :side effects: Moves customer to delivery address input or fulfillment choice.
    """

    if fulfillment_method == FULFILLMENT_METHODS["pickup"]:
        await state.set_state(OrderStates.choosing_fulfillment)
        await _answer_callback_message(
            callback,
            ASK_FULFILLMENT_TEXT,
            build_fulfillment_keyboard(),
        )
        return

    await state.set_state(OrderStates.entering_address)
    await _answer_callback_message(
        callback,
        _get_address_prompt(fulfillment_method, _get_delivery_address_type(data)),
        _get_address_keyboard(fulfillment_method, callback.from_user.id),
    )


async def _save_delivery_time_from_callback(
    callback: CallbackQuery,
    state: FSMContext,
    delivery_time: str,
) -> None:
    """Save selected delivery time and continue the order flow.

    :param callback: Callback query whose chat receives the next prompt.
    :type callback: CallbackQuery
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :param delivery_time: Combined delivery date-time text.
    :type delivery_time: str
    :returns: None.
    :rtype: None
    :side effects: Stores delivery time and asks for phone or sends preview.
    """

    await state.update_data(delivery_time=delivery_time)
    if await _should_return_to_preview(state):
        await _send_preview_from_callback(callback, state)
        return

    await _ask_phone_from_callback(callback, state)


async def _ask_phone(message: Message, state: FSMContext) -> None:
    """Ask the customer for a Russian mobile phone number.

    :param message: Message whose chat receives the phone prompt.
    :type message: Message
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :returns: None.
    :rtype: None
    :side effects: Switches to phone state and shows contact request button.
    """

    await state.set_state(OrderStates.entering_phone)
    await message.answer(ASK_PHONE_TEXT, reply_markup=build_phone_keyboard())
    await _send_phone_shortcuts_message(message, state)


async def _ask_phone_from_callback(
    callback: CallbackQuery,
    state: FSMContext,
) -> None:
    """Ask for phone from callback flow and show quick-profile shortcuts.

    :param callback: Callback query whose message chat receives the prompt.
    :type callback: CallbackQuery
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :returns: None.
    :rtype: None
    :side effects: Switches to phone state and sends phone-related keyboards.
    """

    await state.set_state(OrderStates.entering_phone)
    await _answer_callback_message(
        callback,
        ASK_PHONE_TEXT,
        build_phone_keyboard(),
    )
    if callback.message is not None:
        await _send_phone_shortcuts_message(callback.message, state)


async def _send_phone_shortcuts_message(message: Message, state: FSMContext) -> None:
    """Send optional quick-profile shortcuts for the phone input step.

    :param message: Message whose chat receives the shortcuts keyboard.
    :type message: Message
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :returns: None.
    :rtype: None
    :side effects: Sends shortcut buttons when a recent phone is available.
    """

    if message.from_user is None:
        return

    profile = get_recent_profile(message.from_user.id)
    has_recent_phone = bool(normalize_phone(profile.phone if profile else None))
    if not has_recent_phone:
        return

    await message.answer(
        "Можно пропустить ввод и взять прошлый номер:",
        reply_markup=build_phone_shortcuts_keyboard(True),
    )


async def _save_phone_and_continue(
    message: Message,
    state: FSMContext,
    phone: str,
) -> None:
    """Save normalized phone and continue to compact or full preview.

    :param message: Message whose chat receives the next prompt.
    :type message: Message
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :param phone: Normalized Russian mobile phone number.
    :type phone: str
    :returns: None.
    :rtype: None
    :side effects: Stores phone and removes the contact request keyboard.
    """

    await state.update_data(phone=phone)
    await message.answer("✅ Телефон сохранён.", reply_markup=ReplyKeyboardRemove())
    if await _should_return_to_preview(state):
        await _send_preview(message, state)
        return

    await _send_compact_preview(message, state)


async def _save_phone_and_continue_from_callback(
    callback: CallbackQuery,
    state: FSMContext,
    phone: str,
) -> None:
    """Save normalized phone from callback flow and continue to preview.

    :param callback: Callback query whose message chat receives the next prompt.
    :type callback: CallbackQuery
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :param phone: Normalized Russian mobile phone number.
    :type phone: str
    :returns: None.
    :rtype: None
    :side effects: Stores phone and removes contact reply keyboard.
    """

    await state.update_data(phone=phone)
    await _answer_callback_message(
        callback,
        "✅ Телефон сохранён.",
        ReplyKeyboardRemove(),
    )
    if await _should_return_to_preview(state):
        await _send_preview_from_callback(callback, state)
        return

    await _send_compact_preview_from_callback(callback, state)


async def _ask_cake_count(
    message: Message,
    state: FSMContext,
    cake_weight: str,
) -> None:
    """Ask for the regular cake count after saving cake weight.

    :param message: Message whose chat receives the count prompt.
    :type message: Message
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :param cake_weight: Normalized cake weight text.
    :type cake_weight: str
    :returns: None.
    :rtype: None
    :side effects: Stores cake weight and sends count buttons.
    """

    await state.update_data(cake_weight=cake_weight)
    await state.set_state(OrderStates.choosing_cake_count)
    await message.answer(
        ASK_CAKE_COUNT_TEXT,
        reply_markup=build_cake_count_keyboard(),
    )


async def _ask_cake_count_from_callback(
    callback: CallbackQuery,
    state: FSMContext,
    cake_weight: str,
) -> None:
    """Ask for the regular cake count from a callback chat.

    :param callback: Callback query whose message chat receives the prompt.
    :type callback: CallbackQuery
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :param cake_weight: Normalized cake weight text.
    :type cake_weight: str
    :returns: None.
    :rtype: None
    :side effects: Stores cake weight and sends count buttons.
    """

    await state.update_data(cake_weight=cake_weight)
    await state.set_state(OrderStates.choosing_cake_count)
    await _answer_callback_message(
        callback,
        ASK_CAKE_COUNT_TEXT,
        build_cake_count_keyboard(),
    )


async def _save_cake_quantity(
    message: Message,
    state: FSMContext,
    cake_count: int,
) -> None:
    """Save cake quantity and continue the regular order flow.

    :param message: Message whose chat receives the next step prompt.
    :type message: Message
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :param cake_count: Number of cakes requested.
    :type cake_count: int
    :returns: None.
    :rtype: None
    :side effects: Updates quantity and sends preview or address step.
    """

    data = await state.get_data()
    cake_weight = str(data.get("cake_weight") or "")
    await state.update_data(quantity=_format_cake_quantity(cake_weight, cake_count))

    if await _should_return_to_preview(state):
        if not data.get("address"):
            fulfillment_method = _get_fulfillment_method(data)
            await state.set_state(OrderStates.entering_address)
            await message.answer(
                _get_address_prompt(fulfillment_method),
                reply_markup=_get_address_keyboard(
                    fulfillment_method,
                    message.from_user.id if message.from_user is not None else 0,
                ),
            )
            return

        await _send_preview(message, state)
        return

    await _add_current_item_and_show_cart(message, state)


async def _save_cake_quantity_from_callback(
    callback: CallbackQuery,
    state: FSMContext,
    cake_count: int,
) -> None:
    """Save cake quantity from callback and continue the order flow.

    :param callback: Callback query whose message chat receives the next step.
    :type callback: CallbackQuery
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :param cake_count: Number of cakes requested.
    :type cake_count: int
    :returns: None.
    :rtype: None
    :side effects: Updates quantity and sends preview or address step.
    """

    data = await state.get_data()
    cake_weight = str(data.get("cake_weight") or "")
    await state.update_data(quantity=_format_cake_quantity(cake_weight, cake_count))

    if await _should_return_to_preview(state):
        if not data.get("address"):
            fulfillment_method = _get_fulfillment_method(data)
            await state.set_state(OrderStates.entering_address)
            await _answer_callback_message(
                callback,
                _get_address_prompt(fulfillment_method),
                _get_address_keyboard(fulfillment_method, callback.from_user.id),
            )
            return

        await _send_preview_from_callback(callback, state)
        return

    await _add_current_item_and_show_cart_from_callback(callback, state)


async def _add_current_item_and_show_cart(
    message: Message,
    state: FSMContext,
) -> None:
    """Save the current product and show quick or full cart actions.

    :param message: Message whose chat receives the cart preview.
    :type message: Message
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :returns: None.
    :rtype: None
    :side effects: Appends one item and switches to quick or full cart state.
    """

    items = await _append_current_item(state)
    if len(items) == 1:
        await state.set_state(OrderStates.quick_checkout)
        await message.answer(
            "✅ Товар добавлен.\nВыберите, что делать дальше:",
            reply_markup=build_quick_checkout_keyboard(),
        )
        return

    await state.set_state(OrderStates.reviewing_cart)
    await message.answer(
        build_cart_preview(items),
        reply_markup=build_cart_keyboard(len(items)),
    )


async def _add_current_item_and_show_cart_from_callback(
    callback: CallbackQuery,
    state: FSMContext,
) -> None:
    """Save current product from callback and show quick/full cart actions.

    :param callback: Callback query whose message chat receives the cart.
    :type callback: CallbackQuery
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :returns: None.
    :rtype: None
    :side effects: Appends one item and switches to quick or full cart state.
    """

    items = await _append_current_item(state)
    if len(items) == 1:
        await state.set_state(OrderStates.quick_checkout)
        if callback.message is not None:
            await callback.message.answer(
                "✅ Товар добавлен.\nВыберите, что делать дальше:",
                reply_markup=build_quick_checkout_keyboard(),
            )
        return

    await state.set_state(OrderStates.reviewing_cart)
    if callback.message is not None:
        await callback.message.answer(
            build_cart_preview(items),
            reply_markup=build_cart_keyboard(len(items)),
        )


async def _append_current_item(state: FSMContext) -> list[OrderItem]:
    """Append the current item draft to the order cart.

    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :returns: Cart items after appending the current item.
    :rtype: list[OrderItem]
    """

    data = await state.get_data()
    category = str(data.get("category") or "")
    product_variant = str(data.get("product_variant") or "")
    quantity = str(data.get("quantity") or "")
    item = OrderItem(
        category=category,
        product_variant=product_variant,
        quantity=quantity,
        category_slug=_get_selected_category_slug(data),
        variant_slug=_get_selected_variant_slug(data),
    )
    items = [*(_get_order_items(data)), item]
    await state.update_data(items=[cart_item.to_fsm_data() for cart_item in items])
    await _clear_current_item_fields(state)
    return items


async def _clear_current_item_fields(state: FSMContext) -> None:
    """Clear temporary product fields after moving an item to the cart.

    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :returns: None.
    :rtype: None
    :side effects: Removes current item fields from FSM data.
    """

    await state.update_data(
        category=None,
        product_variant=None,
        quantity=None,
        selected_category_slug=None,
        selected_variant_slug=None,
        cake_weight=None,
    )


async def _send_preview(message: Message, state: FSMContext) -> None:
    """Send the current order preview to a message chat.

    :param message: Message whose chat receives the preview.
    :type message: Message
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :returns: None.
    :rtype: None
    :side effects: Clears edit mode, switches to preview state, and sends text.
    """

    await state.update_data(
        return_to_preview=False,
        compact_preview=False,
    )
    order = _build_order_from_data(await state.get_data())
    await state.set_state(OrderStates.preview)
    await message.answer(
        build_customer_order_preview(order),
        reply_markup=build_preview_keyboard(),
    )


async def _send_preview_from_callback(
    callback: CallbackQuery,
    state: FSMContext,
) -> None:
    """Send the current order preview after a callback action.

    :param callback: Callback query whose message chat receives the preview.
    :type callback: CallbackQuery
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :returns: None.
    :rtype: None
    :side effects: Clears edit mode, switches to preview state, and sends text.
    """

    await state.update_data(
        return_to_preview=False,
        compact_preview=False,
    )
    order = _build_order_from_data(await state.get_data())
    await state.set_state(OrderStates.preview)

    if callback.message is not None:
        await callback.message.answer(
            build_customer_order_preview(order),
            reply_markup=build_preview_keyboard(),
        )


async def _send_compact_preview(message: Message, state: FSMContext) -> None:
    """Send the compact order preview to a message chat.

    :param message: Message whose chat receives the compact preview.
    :type message: Message
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :returns: None.
    :rtype: None
    :side effects: Switches to preview state and stores compact preview mode.
    """

    await state.update_data(
        return_to_preview=False,
        compact_preview=True,
    )
    order = _build_order_from_data(await state.get_data())
    await state.set_state(OrderStates.preview)
    await message.answer(
        build_customer_order_compact_preview(order),
        reply_markup=build_preview_keyboard(),
    )


async def _send_compact_preview_from_callback(
    callback: CallbackQuery,
    state: FSMContext,
) -> None:
    """Send the compact preview to callback chat after phone shortcuts.

    :param callback: Callback query whose message chat receives compact preview.
    :type callback: CallbackQuery
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :returns: None.
    :rtype: None
    :side effects: Switches to preview state and stores compact preview mode.
    """

    await state.update_data(
        return_to_preview=False,
        compact_preview=True,
    )
    order = _build_order_from_data(await state.get_data())
    await state.set_state(OrderStates.preview)
    if callback.message is not None:
        await callback.message.answer(
            build_customer_order_compact_preview(order),
            reply_markup=build_preview_keyboard(),
        )


async def _should_return_to_preview(state: FSMContext) -> bool:
    """Check whether the current edit step should return to preview.

    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :returns: ``True`` when the customer is editing one field from preview.
    :rtype: bool
    """

    data = await state.get_data()
    return bool(data.get("return_to_preview"))


def _get_selected_category_slug(data: dict[str, Any]) -> str:
    """Read the selected category slug from FSM data.

    :param data: FSM data dictionary.
    :type data: dict[str, Any]
    :returns: Selected category slug or an empty string.
    :rtype: str
    """

    return str(data.get("selected_category_slug") or "")


def _get_selected_variant_slug(data: dict[str, Any]) -> str:
    """Read the selected product variant slug from FSM data.

    :param data: FSM data dictionary.
    :type data: dict[str, Any]
    :returns: Selected variant slug or an empty string.
    :rtype: str
    """

    return str(data.get("selected_variant_slug") or "")


def _is_cake_order(data: dict[str, Any]) -> bool:
    """Check whether the current draft is a bird-cherry cake variant.

    :param data: FSM data dictionary.
    :type data: dict[str, Any]
    :returns: ``True`` for cake variants that use weight and count steps.
    :rtype: bool
    """

    return (
        _get_selected_category_slug(data) == REGULAR_CAKE_CATEGORY_SLUG
        and _get_selected_variant_slug(data)
        in {REGULAR_CAKE_VARIANT_SLUG, MINI_CAKE_VARIANT_SLUG}
    )


def _get_cake_weight_step_text(data: dict[str, Any]) -> str:
    """Build the cake combo step text for the selected cake variant.

    :param data: FSM data dictionary.
    :type data: dict[str, Any]
    :returns: Description plus the weight-and-count preset prompt.
    :rtype: str
    """

    description = REGULAR_CAKE_DESCRIPTION_TEXT
    if _get_selected_variant_slug(data) == MINI_CAKE_VARIANT_SLUG:
        description = MINI_CAKE_DESCRIPTION_TEXT

    return f"{description}\n\n{ASK_CAKE_COMBO_TEXT}"


def _get_fulfillment_method(data: dict[str, Any]) -> str:
    """Read the selected fulfillment method from FSM data.

    :param data: FSM data dictionary.
    :type data: dict[str, Any]
    :returns: Human-readable fulfillment method or an empty string.
    :rtype: str
    """

    return str(data.get("fulfillment_method") or "")


def _get_delivery_address_type(data: dict[str, Any]) -> str:
    """Read the selected delivery destination type from FSM data.

    :param data: FSM data dictionary.
    :type data: dict[str, Any]
    :returns: Human-readable destination type or an empty string.
    :rtype: str
    """

    return str(data.get("delivery_address_type") or "")


def _format_delivery_date_option(date_value: str) -> str | None:
    """Format a preset delivery date callback value.

    :param date_value: Callback payload for relative date selection.
    :type date_value: str
    :returns: Human-readable date text or ``None`` for an unknown payload.
    :rtype: str | None
    """

    offsets = {
        "today": ("Сегодня", 0),
        "tomorrow": ("Завтра", 1),
        "day_after_tomorrow": ("Послезавтра", 2),
    }
    option = offsets.get(date_value)
    if option is None:
        return None

    label, day_offset = option
    selected_date = datetime.now().date() + timedelta(days=day_offset)
    return f"{label}, {selected_date.strftime('%d.%m')}"


def _format_delivery_time(delivery_date: str, time_window: str) -> str:
    """Combine selected date and time window into order text.

    :param delivery_date: Selected delivery or pickup date.
    :type delivery_date: str
    :param time_window: Selected or manually entered time window.
    :type time_window: str
    :returns: Combined delivery time text.
    :rtype: str
    """

    if not delivery_date:
        return time_window

    return f"{delivery_date}, {time_window}"


def _get_order_items(data: dict[str, Any]) -> list[OrderItem]:
    """Restore cart items from FSM data.

    :param data: FSM data dictionary.
    :type data: dict[str, Any]
    :returns: Valid product positions stored in the cart.
    :rtype: list[OrderItem]
    """

    raw_items = data.get("items")
    if not isinstance(raw_items, list):
        return []

    items: list[OrderItem] = []
    for raw_item in raw_items:
        if not isinstance(raw_item, dict):
            continue

        category = _optional_string(raw_item.get("category"))
        product_variant = _optional_string(raw_item.get("product_variant"))
        quantity = _optional_string(raw_item.get("quantity"))
        category_slug = _optional_string(raw_item.get("category_slug"))
        variant_slug = _optional_string(raw_item.get("variant_slug"))
        if category is None or product_variant is None or quantity is None:
            continue

        items.append(
            OrderItem(
                category=category,
                product_variant=product_variant,
                quantity=quantity,
                category_slug=category_slug,
                variant_slug=variant_slug,
            )
        )

    return items


def _is_buuzy_category(category_slug: str) -> bool:
    """Check whether a category uses buuzy piece-count rules.

    :param category_slug: Stable category identifier from the catalog.
    :type category_slug: str
    :returns: ``True`` for hot and frozen buuzy categories.
    :rtype: bool
    """

    return category_slug in BUUZY_DELIVERY_MINIMUMS


def _is_semi_finished_category(category_slug: str) -> bool:
    """Check whether a category uses semi-finished amount buttons.

    :param category_slug: Stable category identifier from the catalog.
    :type category_slug: str
    :returns: ``True`` for the semi-finished product category.
    :rtype: bool
    """

    return category_slug == SEMI_FINISHED_CATEGORY_SLUG


def _is_piece_semi_finished_variant(variant_slug: str) -> bool:
    """Check whether a semi-finished variant is sold by piece count.

    :param variant_slug: Stable variant identifier from the catalog.
    :type variant_slug: str
    :returns: ``True`` for cutlets and pancakes sold by pieces.
    :rtype: bool
    """

    return variant_slug in SEMI_FINISHED_PIECE_VARIANT_SLUGS


def _get_semi_finished_amount_prompt(variant_slug: str) -> str:
    """Build the amount prompt for a semi-finished product variant.

    :param variant_slug: Stable variant identifier from the catalog.
    :type variant_slug: str
    :returns: Customer-facing amount prompt with product-specific details.
    :rtype: str
    """

    if variant_slug == "dumplings":
        return (
            "🥟 <b>Сколько пельменей добавить?</b>\n\n"
            "Пельмени говядина/свинина, пачка 500 г.\n"
            "Цена: 750₽ за 500 г. Заморозка.\n\n"
            "Выберите вес кнопкой или введите вручную."
        )

    if variant_slug == "cutlets-beef-pork":
        return (
            "🧆 <b>Сколько котлет добавить?</b>\n\n"
            "Котлеты говядина/свинина, 80 г/шт.\n"
            "Цена: 120₽/шт.\n\n"
            "Выберите количество кнопкой или введите вручную."
        )

    if variant_slug == "beef-pancakes":
        return (
            "🥞 <b>Сколько блинчиков добавить?</b>\n\n"
            "Блинчики с говядиной, 100 г/шт.\n"
            "Цена: 120₽/шт.\n\n"
            "Выберите количество кнопкой или введите вручную."
        )

    if variant_slug == "turkey-broccoli-cutlets":
        return (
            "🦃🥦 <b>Сколько котлет из индейки добавить?</b>\n\n"
            "Котлеты из бедра индейки с брокколи, 100 г/шт.\n"
            "Цена: 150₽/шт.\n\n"
            "Выберите количество кнопкой или введите вручную."
        )

    return ASK_AMOUNT_TEXT


def _get_manual_semi_finished_amount_prompt(variant_slug: str) -> str:
    """Build the manual amount prompt for a semi-finished product.

    :param variant_slug: Stable variant identifier from the catalog.
    :type variant_slug: str
    :returns: Customer-facing manual amount prompt.
    :rtype: str
    """

    if variant_slug == "dumplings":
        return "✍️🥟 Введите вес пельменей, например 500 г, 1 кг или 1.5 кг."

    if variant_slug == "cutlets-beef-pork":
        return "✍️🧆 Введите количество котлет целым числом, например 10."

    if variant_slug == "beef-pancakes":
        return "✍️🥞 Введите количество блинчиков целым числом, например 10."

    if variant_slug == "turkey-broccoli-cutlets":
        return "✍️🦃 Введите количество котлет целым числом, например 10."

    return ASK_AMOUNT_TEXT


def _get_quantity_prompt(category_slug: str, fulfillment_method: str) -> str:
    """Build the quantity prompt for the selected category.

    :param category_slug: Stable category identifier from the catalog.
    :type category_slug: str
    :param fulfillment_method: Human-readable delivery or pickup method.
    :type fulfillment_method: str
    :returns: Customer-facing prompt for entering quantity.
    :rtype: str
    """

    if category_slug == "hot-buuzy":
        minimum = _get_buuzy_minimum(category_slug, fulfillment_method)
        if not fulfillment_method:
            delivery_minimum = BUUZY_DELIVERY_MINIMUMS[category_slug]
            return (
                "🥟 <b>Сколько готовых бууз добавить?</b>\n\n"
                "Выберите количество кнопкой или введите вручную.\n\n"
                f"🏠 Самовывоз: от {minimum} шт одного вида\n"
                f"🚚 Доставка: от {delivery_minimum} шт одного вида\n\n"
                "Если планируете доставку, выбирайте от 30 шт."
            )

        return (
            "🥟 Введите количество готовых бууз в штуках.\n\n"
            f"Условие для способа «{fulfillment_method}»: от {minimum} шт "
            "одного вида."
        )

    if category_slug == "frozen-buuzy":
        minimum = _get_buuzy_minimum(category_slug, fulfillment_method)
        if not fulfillment_method:
            delivery_minimum = BUUZY_DELIVERY_MINIMUMS[category_slug]
            return (
                "❄️ <b>Сколько замороженных бууз добавить?</b>\n\n"
                "Выберите количество кнопкой или введите вручную.\n\n"
                f"🏠 Самовывоз: от {minimum} шт одного вида\n"
                f"🚚 Доставка: от {delivery_minimum} шт одного вида\n\n"
                "Если планируете доставку, выбирайте от 25 шт."
            )

        return (
            "❄️ Введите количество замороженных бууз в штуках.\n\n"
            f"Условие для способа «{fulfillment_method}»: от {minimum} шт "
            "одного вида."
        )

    return ASK_AMOUNT_TEXT


def _get_manual_buuzy_count_prompt(category_slug: str) -> str:
    """Build the manual buuzy count prompt for the selected category.

    :param category_slug: Stable category identifier from the catalog.
    :type category_slug: str
    :returns: Customer-facing prompt for manual buuzy count entry.
    :rtype: str
    """

    if category_slug == "frozen-buuzy":
        return "❄️ Введите количество замороженных бууз целым числом, например 25."

    return "🥟 Введите количество готовых бууз целым числом, например 30."


def _get_quantity_error_text(
    category_slug: str,
    fulfillment_method: str,
    variant_slug: str = "",
) -> str:
    """Build the validation error text for quantity input.

    :param category_slug: Stable category identifier from the catalog.
    :type category_slug: str
    :param fulfillment_method: Human-readable delivery or pickup method.
    :type fulfillment_method: str
    :param variant_slug: Stable variant identifier from the catalog.
    :type variant_slug: str
    :returns: Customer-facing validation error text.
    :rtype: str
    """

    if _is_buuzy_category(category_slug):
        minimum = _get_buuzy_minimum(category_slug, fulfillment_method)
        if not fulfillment_method:
            return (
                "Введите количество бууз целым числом в штуках. "
                f"Минимум для самовывоза — {minimum} шт одного вида. "
                "Для доставки минимум проверим на этапе оформления."
            )

        return (
            "Введите количество бууз целым числом в штуках. "
            f"Минимум для способа «{fulfillment_method}» — {minimum} шт "
            "одного вида."
        )

    if _is_semi_finished_category(category_slug):
        if _is_piece_semi_finished_variant(variant_slug):
            return "Введите целое количество в штуках, например 10."

        return "Введите вес пельменей: 500 г, 1 кг или 1.5 кг."

    return "Введите положительное количество или вес: 1.5 кг, 500 г, 10 шт."


def _parse_quantity(
    value: str | None,
    category_slug: str,
    fulfillment_method: str,
    variant_slug: str = "",
) -> str | None:
    """Parse and normalize quantity according to category rules.

    :param value: Raw text received from the customer.
    :type value: str | None
    :param category_slug: Stable category identifier from the catalog.
    :type category_slug: str
    :param fulfillment_method: Human-readable delivery or pickup method.
    :type fulfillment_method: str
    :param variant_slug: Stable variant identifier from the catalog.
    :type variant_slug: str
    :returns: Normalized quantity text or ``None`` when input is invalid.
    :rtype: str | None
    """

    if not _is_buuzy_category(category_slug):
        if _is_semi_finished_category(category_slug) and (
            _is_piece_semi_finished_variant(variant_slug)
        ):
            piece_count = parse_positive_piece_count(value)
            if piece_count is None:
                return None

            return f"{piece_count} шт"

        return parse_positive_amount(value)

    piece_count = parse_positive_piece_count(value)
    minimum = _get_buuzy_minimum(category_slug, fulfillment_method)
    if piece_count is None or piece_count < minimum:
        return None

    return f"{piece_count} шт"


def _parse_cake_weight(value: str | None, variant_slug: str) -> str | None:
    """Parse regular cake weight from button payload or customer input.

    :param value: Raw weight text or callback payload.
    :type value: str | None
    :param variant_slug: Stable cake variant identifier from the catalog.
    :type variant_slug: str
    :returns: Normalized cake weight in kilograms or ``None`` when invalid.
    :rtype: str | None
    """

    if value is None:
        return None

    normalized_value = value.strip().lower().replace(",", ".")
    for unit in ("кг", "kg"):
        if normalized_value.endswith(unit):
            normalized_value = normalized_value.removesuffix(unit).strip()
            break

    multiplier = 1.0
    for unit in ("гр", "г", "g"):
        if normalized_value.endswith(unit):
            normalized_value = normalized_value.removesuffix(unit).strip()
            multiplier = 0.001
            break

    try:
        weight_kg = float(normalized_value) * multiplier
    except ValueError:
        return None

    min_weight, max_weight = _get_cake_weight_bounds(variant_slug)
    if not min_weight <= weight_kg <= max_weight:
        return None

    return _format_cake_weight(weight_kg)


def _get_cake_weight_bounds(variant_slug: str) -> tuple[float, float]:
    """Get the allowed cake weight range for a cake variant.

    :param variant_slug: Stable cake variant identifier from the catalog.
    :type variant_slug: str
    :returns: Minimum and maximum allowed weight in kilograms.
    :rtype: tuple[float, float]
    """

    if variant_slug == MINI_CAKE_VARIANT_SLUG:
        return MINI_CAKE_MIN_WEIGHT_KG, MINI_CAKE_MAX_WEIGHT_KG

    return REGULAR_CAKE_MIN_WEIGHT_KG, REGULAR_CAKE_MAX_WEIGHT_KG


def _get_manual_cake_weight_prompt(variant_slug: str) -> str:
    """Build the manual cake weight prompt for the selected cake variant.

    :param variant_slug: Stable cake variant identifier from the catalog.
    :type variant_slug: str
    :returns: Customer-facing manual weight prompt.
    :rtype: str
    """

    if variant_slug == MINI_CAKE_VARIANT_SLUG:
        return "✍️🍰 Введите вес мини-торта от 500 г до 1 кг, например 700 г."

    return ASK_MANUAL_CAKE_WEIGHT_TEXT


def _parse_cake_count(value: str | None) -> int | None:
    """Parse a positive whole cake count.

    :param value: Raw count text or callback payload.
    :type value: str | None
    :returns: Positive cake count or ``None`` when invalid.
    :rtype: int | None
    """

    return parse_positive_piece_count(value)


def _format_cake_weight(weight_kg: float) -> str:
    """Format regular cake weight without noisy decimal zeros.

    :param weight_kg: Cake weight in kilograms.
    :type weight_kg: float
    :returns: Human-readable weight text.
    :rtype: str
    """

    return f"{weight_kg:g} кг"


def _format_cake_quantity(cake_weight: str, cake_count: int) -> str:
    """Format regular cake weight and count for the order draft.

    :param cake_weight: Normalized cake weight text.
    :type cake_weight: str
    :param cake_count: Number of cakes requested.
    :type cake_count: int
    :returns: Combined quantity text saved into the order.
    :rtype: str
    """

    return f"{cake_weight}, {cake_count} шт"


def _get_existing_quantity_error(
    data: dict[str, Any],
    category_slug: str,
) -> str | None:
    """Validate already-entered quantity after fulfillment changes.

    :param data: FSM data dictionary with selected fulfillment and quantity.
    :type data: dict[str, Any]
    :param category_slug: Stable category identifier from the catalog.
    :type category_slug: str
    :returns: Error text when quantity must be re-entered, otherwise ``None``.
    :rtype: str | None
    """

    quantity = str(data.get("quantity") or "")
    if not quantity:
        return None

    fulfillment_method = _get_fulfillment_method(data)
    variant_slug = _get_selected_variant_slug(data)
    normalized_quantity = _parse_quantity(
        quantity,
        category_slug,
        fulfillment_method,
        variant_slug,
    )
    if normalized_quantity is not None:
        return None

    return (
        f"{_get_quantity_error_text(category_slug, fulfillment_method, variant_slug)}"
        "\n\n"
        f"{_get_quantity_prompt(category_slug, fulfillment_method)}"
    )


def _get_cart_fulfillment_error(
    data: dict[str, Any],
    fulfillment_method: str,
) -> str | None:
    """Validate cart buuzy quantities against a fulfillment method.

    :param data: FSM data dictionary with cart items.
    :type data: dict[str, Any]
    :param fulfillment_method: Human-readable delivery or pickup method.
    :type fulfillment_method: str
    :returns: Error text when one or more positions violate buuzy minimums.
    :rtype: str | None
    """

    invalid_lines: list[str] = []

    for item in _get_order_items(data):
        category_slug = item.category_slug or ""
        if not _is_buuzy_category(category_slug):
            continue

        normalized_quantity = _parse_quantity(
            item.quantity,
            category_slug,
            fulfillment_method,
        )
        if normalized_quantity is not None:
            continue

        variant_short = _strip_bulk_pricing_from_variant_label(item.product_variant)
        invalid_lines.append(
            f"• {item.category} / {variant_short} — {item.quantity}"
        )

    if not invalid_lines:
        return None

    return (
        "⚠️ <b>Проверка корзины</b>\n\n"
        "<b>Эти позиции не проходят по минимальному количеству:</b>\n"
        f"{chr(10).join(invalid_lines)}\n\n"
        "🛠 <b>Удалите эти позиции из корзины и добавьте заново с нужным "
        "количеством.</b>"
    )


def _strip_bulk_pricing_from_variant_label(variant: str) -> str:
    """Remove optional bulk price hints like ``от 100 шт …₽`` from variant text.

    Used only in cart validation messages so the client sees a shorter line.

    :param variant: Full product variant label from the cart item.
    :type variant: str
    :returns: Variant text without the bulk-quantity price tail.
    :rtype: str
    """

    cleaned = re.sub(
        r",\s*от\s+\d+\s+шт(?:\s+\d+₽)?",
        "",
        variant,
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(r"\s{2,}", " ", cleaned).strip().rstrip(",").strip()
    return cleaned


def _get_buuzy_minimum(category_slug: str, fulfillment_method: str) -> int:
    """Get the minimum buuzy count for category and fulfillment method.

    :param category_slug: Stable category identifier from the catalog.
    :type category_slug: str
    :param fulfillment_method: Human-readable delivery or pickup method.
    :type fulfillment_method: str
    :returns: Minimum order quantity in pieces.
    :rtype: int
    """

    if fulfillment_method == FULFILLMENT_METHODS["pickup"]:
        return BUUZY_PICKUP_MINIMUM

    if not fulfillment_method:
        return BUUZY_PICKUP_MINIMUM

    return BUUZY_DELIVERY_MINIMUMS.get(category_slug, BUUZY_PICKUP_MINIMUM)


def _get_address_prompt(
    fulfillment_method: str,
    delivery_address_type: str = "",
) -> str:
    """Build the address prompt for delivery or pickup.

    :param fulfillment_method: Human-readable delivery or pickup method.
    :type fulfillment_method: str
    :param delivery_address_type: Delivery destination type for delivery orders.
    :type delivery_address_type: str
    :returns: Customer-facing address or pickup-point prompt.
    :rtype: str
    """

    if fulfillment_method == FULFILLMENT_METHODS["pickup"]:
        return ASK_PICKUP_ADDRESS_TEXT

    if delivery_address_type == DELIVERY_ADDRESS_TYPES["metro"]:
        return ASK_DELIVERY_METRO_TEXT

    return ASK_DELIVERY_ADDRESS_TEXT


def _get_address_keyboard(
    fulfillment_method: str,
    user_id: int,
) -> InlineKeyboardMarkup:
    """Build the address-step keyboard for delivery or pickup.

    :param fulfillment_method: Human-readable delivery or pickup method.
    :type fulfillment_method: str
    :param user_id: Telegram user identifier used for quick profile lookup.
    :type user_id: int
    :returns: Pickup-point keyboard for pickup, otherwise address input keyboard.
    :rtype: InlineKeyboardMarkup
    """
    if fulfillment_method == FULFILLMENT_METHODS["pickup"]:
        return build_pickup_point_keyboard()

    profile = get_recent_profile(user_id)
    has_recent_address = bool(
        normalize_required_text(profile.address if profile else None)
    )
    return build_address_input_keyboard(has_recent_address)


async def _start_new_order_from_callback(
    callback: CallbackQuery,
    state: FSMContext,
    send_prompt: bool = True,
) -> None:
    """Start a clean order flow from any entry callback.

    :param callback: Callback query that initiated the flow.
    :type callback: CallbackQuery
    :param state: aiogram FSM context for the customer.
    :type state: FSMContext
    :param send_prompt: Whether to send the category prompt after reset.
    :type send_prompt: bool
    :returns: None.
    :rtype: None
    :side effects: Resets FSM data and enters category selection state.
    """

    user = callback.from_user
    order = _build_empty_order(user)
    await state.set_data(order.to_fsm_data())
    await state.set_state(OrderStates.choosing_category)
    logger.info("Order flow started for telegram_id=%s", user.id)
    if send_prompt and callback.message is not None:
        await callback.message.answer(
            ASK_CATEGORY_TEXT,
            reply_markup=build_category_keyboard(),
        )


def _build_empty_order(user: User) -> OrderDraft:
    """Create an empty order draft from Telegram profile data.

    :param user: Telegram user who starts the order.
    :type user: User
    :returns: Empty order draft with service fields filled.
    :rtype: OrderDraft
    """

    return OrderDraft(
        telegram_id=user.id,
        customer_name=user.full_name,
        username=user.username,
    )


def _build_order_from_data(data: dict[str, Any]) -> OrderDraft:
    """Restore an order draft from FSM data.

    :param data: FSM data dictionary.
    :type data: dict[str, Any]
    :returns: Order draft restored from stored values.
    :rtype: OrderDraft
    """

    created_at_raw = str(data.get("created_at") or "")
    created_at = datetime.fromisoformat(created_at_raw)

    return OrderDraft(
        telegram_id=int(data["telegram_id"]),
        customer_name=str(data["customer_name"]),
        username=_optional_string(data.get("username")),
        category=_optional_string(data.get("category")),
        product_variant=_optional_string(data.get("product_variant")),
        items=_get_order_items(data),
        fulfillment_method=_optional_string(data.get("fulfillment_method")),
        quantity=_optional_string(data.get("quantity")),
        address=_optional_string(data.get("address")),
        delivery_time=_optional_string(data.get("delivery_time")),
        phone=_optional_string(data.get("phone")),
        comment=_optional_string(data.get("comment")),
        created_at=created_at,
    )


def _parse_variant_callback(callback_data: str | None) -> tuple[str, str]:
    """Parse category and variant slugs from variant callback data.

    :param callback_data: Raw callback data from Telegram.
    :type callback_data: str | None
    :returns: Pair of category slug and variant slug.
    :rtype: tuple[str, str]
    """

    value = _strip_prefix(callback_data, VARIANT_CALLBACK_PREFIX)
    category_slug, _, variant_slug = value.partition(":")
    return category_slug, variant_slug


def _strip_prefix(value: str | None, prefix: str) -> str:
    """Remove a known callback prefix from a raw callback value.

    :param value: Raw callback data from Telegram.
    :type value: str | None
    :param prefix: Expected callback prefix.
    :type prefix: str
    :returns: Callback payload after the prefix or an empty string.
    :rtype: str
    """

    if value is None or not value.startswith(prefix):
        return ""

    return value.removeprefix(prefix)


def _optional_string(value: object) -> str | None:
    """Convert an FSM value into an optional string.

    :param value: Raw value from FSM data.
    :type value: object
    :returns: String value or ``None`` for empty values.
    :rtype: str | None
    """

    if value is None or value == "":
        return None

    return str(value)


