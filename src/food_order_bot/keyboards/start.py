"""Keyboards for the bot entry screen."""

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

START_ORDER_CALLBACK = "order:start"


def build_start_order_keyboard() -> InlineKeyboardMarkup:
    """Build the inline keyboard that starts the order scenario.

    :returns: Telegram inline keyboard with a single order start button.
    :rtype: InlineKeyboardMarkup
    """

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Оформить новый 🧺",
                    callback_data=START_ORDER_CALLBACK,
                )
            ]
        ]
    )
