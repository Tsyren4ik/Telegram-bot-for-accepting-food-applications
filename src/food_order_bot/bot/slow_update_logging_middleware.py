"""Update-level middleware for diagnosing slow Telegram event handling."""

from __future__ import annotations

import logging
import time
from collections.abc import Awaitable, Callable
from typing import Any

from aiogram.types import CallbackQuery, Message, Update

logger = logging.getLogger(__name__)

_SLOW_UPDATE_THRESHOLD_MS = 1500.0


def _describe_update_for_log(update: Update) -> str:
    """Build a short human-readable summary of an update for log lines.

    :param update: Telegram update envelope.
    :type update: Update
    :returns: One-line description, for example ``callback order:start`` or
        ``message cmd=/start``.
    :rtype: str
    """

    if update.callback_query is not None:
        cq = update.callback_query
        data = cq.data or ""
        return f"callback data={data!r}"

    if update.message is not None:
        msg = update.message
        return _describe_message_for_log(msg)

    return "other"


def _describe_message_for_log(message: Message) -> str:
    """Summarize a message update for logging.

    :param message: Telegram message payload.
    :type message: Message
    :returns: Short description including command when present.
    :rtype: str
    """

    if message.text and message.text.startswith("/"):
        parts = message.text.split(maxsplit=1)
        return f"message cmd={parts[0]!r}"

    return "message (non-command)"


async def log_slow_updates_middleware(
    handler: Callable[[Update, dict[str, Any]], Awaitable[Any]],
    event: Update,
    data: dict[str, Any],
) -> Any:
    """Log updates whose full handling chain exceeds a threshold.

    Used to separate "Telegram/network delivered late" from "handler CPU/blocking
    is slow" by comparing with aiogram's own ``Duration`` log for the same
    ``update_id``.

    :param handler: Next middleware or final update handler.
    :type handler: Callable[[Update, dict[str, Any]], Awaitable[Any]]
    :param event: Incoming ``Update`` instance.
    :type event: Update
    :param data: Dispatcher context mapping.
    :type data: dict[str, Any]
    :returns: Whatever the inner handler returns.
    :rtype: Any
    """

    started = time.perf_counter()
    try:
        return await handler(event, data)
    finally:
        elapsed_ms = (time.perf_counter() - started) * 1000
        if elapsed_ms < _SLOW_UPDATE_THRESHOLD_MS:
            return

        user_id: int | None = None
        if event.callback_query is not None:
            user_id = _callback_user_id(event.callback_query)
        elif event.message is not None and event.message.from_user is not None:
            user_id = event.message.from_user.id

        logger.warning(
            "Slow update update_id=%s took %.0f ms kind=%s telegram_id=%s",
            event.update_id,
            elapsed_ms,
            _describe_update_for_log(event),
            user_id,
        )


def _callback_user_id(callback: CallbackQuery) -> int | None:
    """Read Telegram user id from a callback query when present.

    :param callback: Callback query envelope.
    :type callback: CallbackQuery
    :returns: User id or ``None`` when ``from_user`` is missing.
    :rtype: int | None
    """

    if callback.from_user is None:
        return None
    return callback.from_user.id
