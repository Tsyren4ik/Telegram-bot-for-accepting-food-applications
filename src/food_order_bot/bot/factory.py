"""Factory functions for aiogram bot runtime objects."""

from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from food_order_bot.bot.dispatcher import FoodOrderDispatcher
from food_order_bot.bot.slow_update_logging_middleware import (
    log_slow_updates_middleware,
)
from food_order_bot.config.settings import AppConfig
from food_order_bot.scenarios.order import router as order_router
from food_order_bot.scenarios.start import router as start_router


def create_bot(config: AppConfig) -> Bot:
    """Create a Telegram bot instance from application configuration.

    :param config: Parsed application configuration.
    :type config: AppConfig
    :returns: Configured aiogram bot instance.
    :rtype: Bot
    """

    return Bot(
        token=config.bot.token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )


def create_dispatcher(config: AppConfig) -> FoodOrderDispatcher:
    """Create the aiogram dispatcher with the configured FSM storage.

    Registers an update-level middleware that logs unusually slow updates to
    help diagnose polling conflicts and handler stalls.

    :param config: Parsed application configuration.
    :type config: AppConfig
    :returns: Dispatcher ready for handler registration.
    :rtype: FoodOrderDispatcher
    :raises RuntimeError: If the configured FSM storage backend is unsupported.
    """

    if config.state_storage != "memory":
        raise RuntimeError(
            "Only ORDER_STATE_STORAGE=memory is supported at the preparation stage."
        )

    dispatcher = FoodOrderDispatcher(
        storage=MemoryStorage(),
        config=config,
        conflict_streak_exit=config.telegram_conflict_streak_exit,
    )
    dispatcher.update.outer_middleware(log_slow_updates_middleware)
    dispatcher.include_router(start_router)
    dispatcher.include_router(order_router)

    return dispatcher
