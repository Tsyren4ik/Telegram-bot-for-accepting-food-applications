"""Services for delivering confirmed orders to the business side."""

from __future__ import annotations

import logging

from aiogram import Bot

from food_order_bot.models import OrderDraft, build_manager_order_message

logger = logging.getLogger(__name__)


async def send_order_to_manager(
    bot: Bot,
    manager_chat_id: str,
    order: OrderDraft,
) -> None:
    """Send a confirmed order to the manager chat or work channel.

    :param bot: Configured aiogram bot instance.
    :type bot: Bot
    :param manager_chat_id: Telegram user, group, or channel identifier that
        receives completed orders.
    :type manager_chat_id: str
    :param order: Completed order draft confirmed by the customer.
    :type order: OrderDraft
    :returns: None.
    :rtype: None
    :raises aiogram.exceptions.TelegramAPIError: If Telegram rejects or fails
        the send request.
    :side effects: Sends the final order message through Telegram.
    """

    logger.info("Sending order to manager for telegram_id=%s", order.telegram_id)
    await bot.send_message(
        chat_id=manager_chat_id,
        text=build_manager_order_message(order),
    )
