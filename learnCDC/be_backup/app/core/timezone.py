from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Optional

try:
    from zoneinfo import ZoneInfo
except Exception:  # pragma: no cover
    ZoneInfo = None  # type: ignore


DEFAULT_TZ = os.getenv("APP_TZ", "Asia/Ho_Chi_Minh")


def get_tz(tz_name: Optional[str] = None):
    """
    Lay timezone theo ten hoac APP_TZ, fallback ve UTC.

    Tra ve:
        tzinfo: Doi tuong timezone.
    """
    name = tz_name or os.getenv("APP_TZ", DEFAULT_TZ)
    if ZoneInfo is not None:
        try:
            return ZoneInfo(name)
        except Exception:
            pass
    # Fallback to UTC if ZoneInfo not available or tz invalid
    return timezone.utc


def now_tz(tz_name: Optional[str] = None) -> datetime:
    """
    Lay thoi gian hien tai theo timezone.

    Tra ve:
        datetime: Thoi gian hien tai theo tz.
    """
    return datetime.now(get_tz(tz_name))


def today_tz(tz_name: Optional[str] = None):
    """
    Lay ngay hien tai theo timezone.

    Tra ve:
        date: Ngay hien tai theo tz.
    """
    return now_tz(tz_name).date()


def iso_now_tz(tz_name: Optional[str] = None) -> str:
    """
    Lay thoi gian hien tai theo ISO format.

    Tra ve:
        str: ISO timestamp.
    """
    return now_tz(tz_name).isoformat()


def strftime_now_tz(fmt: str, tz_name: Optional[str] = None) -> str:
    """
    Dinh dang thoi gian hien tai theo format.

    Tra ve:
        str: Chuoi thoi gian da format.
    """
    return now_tz(tz_name).strftime(fmt)

