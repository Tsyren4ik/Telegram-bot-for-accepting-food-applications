"""Environment-based configuration for the Telegram food order bot."""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass(frozen=True, slots=True)
class BotConfig:
    """Store Telegram-specific settings required to run the bot.

    :param token: Telegram bot token received from BotFather.
    :type token: str
    :param manager_chat_id: Telegram user, group, or channel identifier that
        receives completed orders.
    :type manager_chat_id: str
    :param public_link: Optional public link to the bot used in auto-replies.
    :type public_link: str | None
    """

    token: str
    manager_chat_id: str
    public_link: str | None = None


@dataclass(frozen=True, slots=True)
class AppConfig:
    """Store runtime settings used by the application.

    :param bot: Telegram-specific bot settings.
    :type bot: BotConfig
    :param environment: Current runtime environment name.
    :type environment: str
    :param state_storage: FSM storage backend name. The initial implementation
        uses ``memory`` for local development and MVP usage.
    :type state_storage: str
    :param telegram_conflict_streak_exit: Stop polling after this many
        consecutive ``TelegramConflictError`` responses. ``0`` keeps retrying
        forever like stock aiogram.
    :type telegram_conflict_streak_exit: int
    """

    bot: BotConfig
    environment: str
    state_storage: str
    telegram_conflict_streak_exit: int


def _require_env(env: Mapping[str, str], name: str) -> str:
    """Read a required environment variable and reject empty values.

    :param env: Mapping with environment values.
    :type env: Mapping[str, str]
    :param name: Name of the required variable.
    :type name: str
    :returns: The stripped variable value.
    :rtype: str
    :raises RuntimeError: If the variable is missing or empty.
    """

    value = env.get(name, "").strip()
    if not value:
        raise RuntimeError(f"Environment variable {name} is required.")

    return value


def _optional_non_negative_int(
    env: Mapping[str, str],
    name: str,
    default: int,
) -> int:
    """Parse a non-negative integer from the environment.

    :param env: Mapping with environment values.
    :type env: Mapping[str, str]
    :param name: Variable name.
    :type name: str
    :param default: Value used when the variable is unset or empty.
    :type default: int
    :returns: Parsed integer or the default.
    :rtype: int
    :raises RuntimeError: If the value is present but not a non-negative integer.
    """

    raw = env.get(name, "").strip()
    if not raw:
        return default

    try:
        parsed = int(raw, 10)
    except ValueError as error:
        raise RuntimeError(
            f"Environment variable {name} must be a non-negative integer."
        ) from error

    if parsed < 0:
        raise RuntimeError(f"Environment variable {name} must be non-negative.")

    return parsed


def load_config(env: Mapping[str, str] | None = None) -> AppConfig:
    """Load application settings from ``.env`` and process environment.

    :param env: Optional mapping used instead of ``os.environ``. This is useful
        for tests and scripted checks.
    :type env: Mapping[str, str] | None
    :returns: Parsed immutable application configuration.
    :rtype: AppConfig
    :raises RuntimeError: If a required variable is missing or empty.
    """

    load_dotenv()
    source = os.environ if env is None else env

    bot_config = BotConfig(
        token=_require_env(source, "BOT_TOKEN"),
        manager_chat_id=_require_env(source, "MANAGER_CHAT_ID"),
        public_link=source.get("BOT_PUBLIC_LINK", "").strip() or None,
    )

    return AppConfig(
        bot=bot_config,
        environment=source.get("ENVIRONMENT", "local").strip() or "local",
        state_storage=source.get("ORDER_STATE_STORAGE", "memory").strip() or "memory",
        telegram_conflict_streak_exit=_optional_non_negative_int(
            source,
            "TELEGRAM_CONFLICT_STREAK_EXIT",
            default=15,
        ),
    )
