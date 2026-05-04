"""Application entry point for the Telegram food order bot."""

from __future__ import annotations

import asyncio
import hashlib
import logging
import msvcrt
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import BinaryIO

from aiogram import Bot
from aiogram.exceptions import TelegramNetworkError
from aiogram.types import BotCommand

from food_order_bot.bot.dispatcher import PollingConflictFatalError
from food_order_bot.bot.factory import create_bot, create_dispatcher
from food_order_bot.config.settings import load_config

logger = logging.getLogger(__name__)

# Only message + callback_query: fewer unrelated updates in the queue.
POLLING_ALLOWED_UPDATES: list[str] = ["message", "callback_query"]


class BotAlreadyRunningError(RuntimeError):
    """Signal that the same bot is already polling on this computer."""


def setup_logging() -> None:
    """Configure basic logging for local bot execution.

    :returns: None.
    :rtype: None
    :side effects: Configures the root logging handler and level.
    """

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


async def setup_bot_menu(bot: Bot) -> None:
    """Register the customer-facing Telegram bot menu commands.

    :param bot: Configured aiogram bot instance.
    :type bot: Bot
    :returns: None.
    :rtype: None
    :side effects: Updates the command list shown by Telegram's Menu button.
    """

    try:
        await bot.set_my_commands(
            [
                BotCommand(command="start", description="Запуск бота"),
            ]
        )
    except TelegramNetworkError:
        logger.warning(
            "Could not update bot menu because Telegram API is unavailable. "
            "Polling will continue.",
            exc_info=True,
        )


@contextmanager
def single_instance_lock(bot_token: str) -> Iterator[None]:
    """Prevent running two local polling instances for the same Telegram bot.

    Telegram allows only one active ``getUpdates`` polling process per bot
    token. This lock catches duplicate local starts before Telegram begins
    returning conflict errors.

    :param bot_token: Telegram bot token used to derive a lock file name.
    :type bot_token: str
    :returns: Context manager that owns the local process lock.
    :rtype: Iterator[None]
    :raises RuntimeError: If another local process already owns the lock.
    :side effects: Creates and locks a small file in the system temp directory.
    """

    lock_file = _open_lock_file(bot_token)
    lock_acquired = False
    try:
        try:
            msvcrt.locking(lock_file.fileno(), msvcrt.LK_NBLCK, 1)
            lock_acquired = True
        except OSError as error:
            raise BotAlreadyRunningError(
                "Бот уже запущен в другом окне терминала на этом компьютере. "
                "Остановите второй процесс через Ctrl+C и запустите снова."
            ) from error

        yield
    finally:
        try:
            if lock_acquired:
                lock_file.seek(0)
                msvcrt.locking(lock_file.fileno(), msvcrt.LK_UNLCK, 1)
        finally:
            lock_file.close()


def _open_lock_file(bot_token: str) -> BinaryIO:
    """Open a per-token lock file for the local bot process.

    :param bot_token: Telegram bot token used to derive a stable lock name.
    :type bot_token: str
    :returns: Binary file object ready to be locked.
    :rtype: BinaryIO
    """

    token_hash = hashlib.sha256(bot_token.encode("utf-8")).hexdigest()[:16]
    lock_path = Path(tempfile.gettempdir()) / f"food_order_bot_{token_hash}.lock"
    lock_file = lock_path.open("a+b")
    lock_file.write(b"0")
    lock_file.flush()
    lock_file.seek(0)
    return lock_file


async def prepare_bot_for_polling(bot: Bot) -> None:
    """Remove webhook state before long polling.

    If a webhook was configured earlier, ``getUpdates`` conflicts with it.
    ``drop_pending_updates`` clears the queue so the process does not replay
    a huge backlog after downtime.

    :param bot: Configured aiogram bot instance.
    :type bot: Bot
    :returns: None.
    :rtype: None
    :side effects: Calls Telegram ``deleteWebhook`` when the API is reachable.
    """

    try:
        await bot.delete_webhook(drop_pending_updates=True)
    except TelegramNetworkError:
        logger.warning(
            "Could not delete webhook because Telegram API is unavailable. "
            "Polling will continue.",
            exc_info=True,
        )


async def main() -> None:
    """Load configuration and start the Telegram bot polling loop.

    :returns: None.
    :rtype: None
    :raises RuntimeError: If required environment variables are missing.
    :side effects: Opens a Telegram polling session until the process stops.
    """

    setup_logging()
    config = load_config()
    logger.info("Starting bot in environment=%s", config.environment)
    with single_instance_lock(config.bot.token):
        bot = create_bot(config)
        dispatcher = create_dispatcher(config)

        try:
            await prepare_bot_for_polling(bot)
            await setup_bot_menu(bot)
            await dispatcher.start_polling(
                bot,
                close_bot_session=False,
                allowed_updates=POLLING_ALLOWED_UPDATES,
            )
        finally:
            await bot.session.close()


def run() -> None:
    """Run the asynchronous bot entry point from a synchronous context.

    :returns: None.
    :rtype: None
    :side effects: Starts and owns the application's asyncio event loop.
    """

    try:
        asyncio.run(main())
    except BotAlreadyRunningError as error:
        logger.error("%s", error)
        raise SystemExit(1) from error
    except PollingConflictFatalError as error:
        logger.critical("%s", error)
        raise SystemExit(2) from error


if __name__ == "__main__":
    run()
