"""In-memory storage for quick customer profile shortcuts."""

from __future__ import annotations

from collections import OrderedDict
from copy import deepcopy
from dataclasses import dataclass
from typing import Any


@dataclass(slots=True)
class RecentProfile:
    """Store reusable customer profile fields for faster checkout.

    :param address: Last used delivery address.
    :type address: str | None
    :param phone: Last used normalized phone number.
    :type phone: str | None
    """

    address: str | None = None
    phone: str | None = None


MAX_RECENT_USERS = 2000
_RECENT_PROFILE_BY_USER_ID: OrderedDict[int, RecentProfile] = OrderedDict()


def save_recent_profile(user_id: int, address: str | None, phone: str | None) -> None:
    """Persist last used address and phone for quick profile shortcuts.

    :param user_id: Telegram user identifier.
    :type user_id: int
    :param address: Last used address text.
    :type address: str | None
    :param phone: Last used normalized phone text.
    :type phone: str | None
    :returns: None.
    :rtype: None
    :side effects: Creates or updates the in-memory profile entry.
    """

    current_profile = _RECENT_PROFILE_BY_USER_ID.get(user_id, RecentProfile())
    if address:
        current_profile.address = address
    if phone:
        current_profile.phone = phone
    _set_lru_value(_RECENT_PROFILE_BY_USER_ID, user_id, current_profile)


def get_recent_profile(user_id: int) -> RecentProfile | None:
    """Return a deep-copied quick profile for the provided user.

    :param user_id: Telegram user identifier.
    :type user_id: int
    :returns: Recent profile or ``None`` when it does not exist.
    :rtype: RecentProfile | None
    """

    profile = _RECENT_PROFILE_BY_USER_ID.get(user_id)
    if profile is None:
        return None
    return deepcopy(profile)


def _set_lru_value(storage: OrderedDict[int, Any], key: int, value: Any) -> None:
    """Store a value in bounded in-memory storage with LRU eviction.

    :param storage: Ordered mapping used as LRU storage.
    :type storage: OrderedDict[int, Any]
    :param key: Telegram user identifier used as a storage key.
    :type key: int
    :param value: Value to store for the provided key.
    :type value: Any
    :returns: None.
    :rtype: None
    :side effects: Mutates ``storage`` and evicts the oldest entry when the
        user limit is exceeded.
    """

    if key in storage:
        storage.pop(key)

    storage[key] = value
    if len(storage) > MAX_RECENT_USERS:
        storage.popitem(last=False)
