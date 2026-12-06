"""Automatic timezone resolution from coordinates.

``timezonefinder`` replaces JS ``geo-tz`` (coordinate -> IANA name) and the
stdlib ``zoneinfo`` replaces the JS ``Intl`` API (DST-aware offsets).

Where the JS code builds dates in the *machine's* local timezone, this port
uses the location's own timezone, so results do not depend on the host.
"""

from dataclasses import dataclass
from datetime import date, datetime, timezone
from functools import lru_cache
from typing import Optional
from zoneinfo import ZoneInfo


@dataclass
class TimezoneResult:
    timezone_name: str  # IANA name, e.g. "Asia/Jerusalem"
    offset: float  # UTC offset in hours for the given date, e.g. 2 or 3
    dst: bool  # is DST active on the given date?
    dst_label: str  # "שעון קיץ" / "שעון חורף" / "Summer Time" / "Standard Time"


@lru_cache(maxsize=1)
def _finder():
    from timezonefinder import TimezoneFinder

    return TimezoneFinder()


def guess_timezone_name(lat: float, lng: float) -> Optional[str]:
    """IANA timezone name for a coordinate. Raises ValueError for out-of-range input.

    ``Asia/Hebron`` (Judea and Samaria) becomes ``Asia/Jerusalem``: the Israeli
    towns there use Israel time. This also applies to Palestinian towns.
    """
    name = _finder().timezone_at(lat=lat, lng=lng)
    return "Asia/Jerusalem" if name == "Asia/Hebron" else name


def _offset_hours(moment: datetime, tz: ZoneInfo) -> float:
    return moment.astimezone(tz).utcoffset().total_seconds() / 3600


def get_timezone_info_from_name(date_str: str, timezone_name: str) -> TimezoneResult:
    """Offset and DST state of ``timezone_name`` on ``date_str`` (YYYY-MM-DD)."""
    tz = ZoneInfo(timezone_name)
    noon_utc = datetime.combine(date.fromisoformat(date_str), datetime.min.time(), timezone.utc).replace(hour=12)
    offset = _offset_hours(noon_utc, tz)

    year = noon_utc.astimezone(tz).year
    jan = _offset_hours(datetime(year, 1, 15, 12, tzinfo=tz), tz)
    jul = _offset_hours(datetime(year, 7, 15, 12, tzinfo=tz), tz)
    # DST is active when the offset differs from the standard (winter) offset.
    # min() handles the southern hemisphere, where January is summer.
    dst = offset != min(jan, jul)

    if timezone_name == "Asia/Jerusalem":
        label = "שעון קיץ" if dst else "שעון חורף"
    else:
        label = "Summer Time" if dst else "Standard Time"
    return TimezoneResult(timezone_name, offset, dst, label)


def resolve_timezone(lat: float, lng: float, date_str: str, timezone_name: Optional[str] = None) -> TimezoneResult:
    """Use ``timezone_name`` when given, else guess it from the coordinates."""
    name = timezone_name or guess_timezone_name(lat, lng)
    if not name:
        raise ValueError(
            f"Cannot determine timezone for coordinates ({lat}, {lng}). "
            'Please provide timezone_name (e.g. "Asia/Jerusalem", "America/New_York").'
        )
    return get_timezone_info_from_name(date_str, name)


def get_timezone_info(date_str: str, timezone_name: str) -> tuple[float, bool]:
    """Legacy helper used by ``Zmanim.from_city_row``: (offset, dst).

    Like the JS version: offset at 00:00 UTC of ``date_str``, and DST means
    "offset differs from the 1 January offset" (no southern-hemisphere check).
    """
    tz = ZoneInfo(timezone_name)
    midnight_utc = datetime.combine(date.fromisoformat(date_str), datetime.min.time(), timezone.utc)
    offset = _offset_hours(midnight_utc, tz)
    year = midnight_utc.astimezone(tz).year
    jan_offset = _offset_hours(datetime(year, 1, 1, tzinfo=tz), tz)
    return offset, offset != jan_offset
