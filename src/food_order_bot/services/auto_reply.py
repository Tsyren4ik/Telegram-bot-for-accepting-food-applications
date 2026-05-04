"""Reusable texts for moving manual customers into the bot flow."""

from __future__ import annotations

DEFAULT_BOT_LINK = "https://t.me/your_bot"


def build_order_auto_reply(bot_link: str | None = None) -> str:
    """Build the manager-facing auto-reply template for customers.

    :param bot_link: Public link to the Telegram bot. When omitted, a
        placeholder link is used and can be replaced by the manager.
    :type bot_link: str | None
    :returns: Ready-to-send customer text with the bot link and manual fallback.
    :rtype: str
    """

    link = bot_link or DEFAULT_BOT_LINK

    return (
        "Здравствуйте! Заказ удобнее оформить через бот:\n"
        f"{link}\n\n"
        "Это занимает меньше минуты: выберите товар, количество, доставку "
        "и телефон.\n\n"
        "Если удобнее вручную, напишите сюда одним сообщением: что нужно, "
        "количество, адрес, время и телефон."
    )
