"""Custom aiogram dispatcher with stricter handling of Telegram polling conflicts."""

from __future__ import annotations

import logging
from collections.abc import AsyncGenerator
from typing import Any

from aiogram import loggers
from aiogram.client.bot import Bot
from aiogram.dispatcher.dispatcher import Dispatcher
from aiogram.exceptions import TelegramConflictError
from aiogram.methods import GetUpdates
from aiogram.types import Update
from aiogram.utils.backoff import Backoff, BackoffConfig

DEFAULT_BACKOFF_CONFIG = BackoffConfig(
    min_delay=1.0,
    max_delay=5.0,
    factor=1.3,
    jitter=0.1,
)

logger = logging.getLogger(__name__)


class PollingConflictFatalError(RuntimeError):
    """Raised when Telegram repeatedly reports another active ``getUpdates`` client."""


class FoodOrderDispatcher(Dispatcher):
    """Dispatcher that stops polling after sustained ``TelegramConflictError`` streaks.

    Aiogram's default listener retries forever on any transport/API error. For
    ``TelegramConflictError`` that only produces log spam until the duplicate
    poller is removed. This subclass exits after ``conflict_streak_exit``
    consecutive conflicts so the operator gets a single clear failure.
    """

    def __init__(
        self,
        *,
        conflict_streak_exit: int = 0,
        **kwargs: Any,
    ) -> None:
        """Create a dispatcher with optional conflict streak limit.

        :param conflict_streak_exit: Number of consecutive ``TelegramConflictError``
            responses from ``getUpdates`` after which polling stops. ``0`` disables
            this behaviour (same as stock aiogram).
        :type conflict_streak_exit: int
        :param kwargs: Keyword arguments forwarded to ``Dispatcher`` (for example
            ``storage`` and ``config``). Must not include ``conflict_streak_exit``.
        :side effects: Stores the conflict limit on the instance.
        """

        super().__init__(**kwargs)
        self._conflict_streak_exit = conflict_streak_exit

    async def _listen_updates(
        self,
        bot: Bot,
        polling_timeout: int = 30,
        backoff_config: BackoffConfig = DEFAULT_BACKOFF_CONFIG,
        allowed_updates: list[str] | None = None,
    ) -> AsyncGenerator[Update, None]:
        """Yield updates from Telegram, exiting on sustained polling conflicts.

        Logic matches aiogram's default listener, with an extra branch for
        ``TelegramConflictError`` when ``conflict_streak_exit`` is enabled.

        :param bot: Aiogram bot instance used for ``getUpdates``.
        :type bot: Bot
        :param polling_timeout: Long-polling timeout in seconds.
        :type polling_timeout: int
        :param backoff_config: Backoff parameters between retries.
        :type backoff_config: BackoffConfig
        :param allowed_updates: Optional update type filter for ``getUpdates``.
        :type allowed_updates: list[str] | None
        :yields: Parsed ``Update`` objects from Telegram.
        :rtype: AsyncGenerator[Update, None]
        :raises PollingConflictFatalError: If conflict streak exceeds the limit.
        """

        backoff = Backoff(config=backoff_config)
        get_updates = GetUpdates(
            timeout=polling_timeout,
            allowed_updates=allowed_updates,
        )
        kwargs: dict[str, Any] = {}
        if bot.session.timeout:
            kwargs["request_timeout"] = int(bot.session.timeout + polling_timeout)
        failed = False
        conflict_streak = 0
        limit = self._conflict_streak_exit

        while True:
            try:
                updates = await bot(get_updates, **kwargs)
            except TelegramConflictError as error:
                conflict_streak += 1
                logger.warning(
                    "TelegramConflictError при getUpdates (подряд %s): другой процесс "
                    "с тем же BOT_TOKEN уже получает апдейты. Следующая попытка через "
                    "backoff; остановите дубликат поллинга. bot_id=%s",
                    conflict_streak,
                    bot.id,
                )
                if limit and conflict_streak >= limit:
                    raise PollingConflictFatalError(
                        "Telegram отвечает, что этот же бот уже получает обновления "
                        "в другом процессе (второй getUpdates / long polling). "
                        "Остановите другой экземпляр: второй терминал, сервер, Docker, "
                        "облако или бота с тем же токеном. При необходимости "
                        "отзовите токен в @BotFather и пропишите новый "
                        "BOT_TOKEN в .env."
                    ) from error

                failed = True
                loggers.dispatcher.error(
                    "Failed to fetch updates - %s: %s",
                    type(error).__name__,
                    error,
                )
                loggers.dispatcher.warning(
                    "Sleep for %f seconds and try again... (tryings = %d, bot id = %d)",
                    backoff.next_delay,
                    backoff.counter,
                    bot.id,
                )
                await backoff.asleep()
                continue
            except Exception as error:  # noqa: BLE001
                conflict_streak = 0
                failed = True
                logger.warning(
                    "Ошибка getUpdates (%s), повтор через backoff. Проверьте сеть и "
                    "доступность api.telegram.org. bot_id=%s",
                    type(error).__name__,
                    bot.id,
                )
                loggers.dispatcher.error(
                    "Failed to fetch updates - %s: %s",
                    type(error).__name__,
                    error,
                )
                loggers.dispatcher.warning(
                    "Sleep for %f seconds and try again... (tryings = %d, bot id = %d)",
                    backoff.next_delay,
                    backoff.counter,
                    bot.id,
                )
                await backoff.asleep()
                continue

            conflict_streak = 0
            if failed:
                loggers.dispatcher.info(
                    "Connection established (tryings = %d, bot id = %d)",
                    backoff.counter,
                    bot.id,
                )
                backoff.reset()
                failed = False

            for update in updates:
                yield update
                get_updates.offset = update.update_id + 1
