"""Start commands for opening the bot entry screen."""

from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message

from food_order_bot.keyboards.start import build_start_order_keyboard

router = Router(name="start")

WELCOME_TEXT = (
    "👋 <b>Здравствуйте! 🤗 Домашние бурятские буузы с доставкой</b>\n\n"
    "<i>Как у бабушки в деревне — вкусно и по-домашнему! 🏡👵</i>\n\n"
    "📝 <b><u><i>Оформим заказ за пару минут:</i></u></b>\n"
    "🥟 Какие буузики хотите?\n"
    "🔢 Сколько штук?\n"
    "📍 Адрес доставки\n"
    "⏰ Когда привезти?\n"
    "📞 Ваш телефон?\n\n"
    "✅ <u><i>Бабушка получит заказ только после вашего подтверждения</i></u>"
)

@router.message(CommandStart())
async def handle_start(message: Message) -> None:
    """Send the welcome message and order start button.

    :param message: Incoming Telegram message with the ``/start`` command.
    :type message: Message
    :returns: None.
    :rtype: None
    :side effects: Sends a message to the user through Telegram.
    """

    await message.answer(
        WELCOME_TEXT,
        reply_markup=build_start_order_keyboard(),
    )
