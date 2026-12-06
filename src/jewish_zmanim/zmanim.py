"""Halachic times for a location and date. Port of src/zmanim.ts."""

import math
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone, tzinfo
from typing import Optional, Union
from zoneinfo import ZoneInfo

from . import calendar
from .solar import SunTimes, calc_sun_times, elevated_zenith, sunrise_zenith
from .timezone import TimezoneResult, get_timezone_info, guess_timezone_name, resolve_timezone

When = Union[date, datetime]


@dataclass
class CityRow:
    latitude: float
    longitude: float
    country_en: str
    city_en: Optional[str] = None
    tz_name: Optional[str] = None
    elevation: Optional[float] = None


@dataclass
class CityInfo:
    latitude: float
    longitude: float
    country: str
    city: str
    timezone: float  # UTC offset in hours
    dst: bool
    candle_minutes: int  # minutes before sunset for candle lighting ("min" in JS)
    elevation: float = 0
    tefillin_deg: Optional[float] = None  # default: Israel 11.5, others 10.2
    timezone_name: Optional[str] = None


@dataclass
class ZmanimTimes:
    alos_hashachar: str
    tefillin: str
    netz_hachama: str
    krias_shema: str
    sof_zman_shema_mga: str
    tefila: str
    chatzos: str
    mincha_gedola: str
    plag_hamincha: str
    shkiah: str
    shkiah_elevated: str
    tzes_hakochavim: str
    tzeis_rt: str
    shabbos_enter: str
    shabbos_enter_unix: float  # epoch seconds (NaN when there is no sunset)
    shabbos_exit: str
    shabbos_exit_unix: float
    is_shabbat: bool
    is_yom_tov: bool
    dst: bool
    date: str


def _to_time(v: float, floor: bool = False) -> str:
    """Decimal hours -> "H:MM:SS". Keeps the JS output for NaN and negative values."""
    if math.isnan(v):
        return "NaN:NaN:NaN"
    total = math.floor(v * 3600) if floor else math.ceil(v * 3600)
    h = total // 3600
    m = math.floor(math.fmod(total, 3600) / 60)  # fmod = JS % (sign of dividend)
    s = int(math.fmod(total, 60))
    return f"{h}:{str(m).rjust(2, '0')}:{str(s).rjust(2, '0')}"


def _zone(name: Optional[str], offset_hours: float) -> tzinfo:
    try:
        return ZoneInfo(name)
    except Exception:  # missing or unknown name
        return timezone(timedelta(hours=offset_hours))


def _local(when: When, tz: Optional[tzinfo]) -> When:
    """An aware datetime becomes wall-clock time at the location; naive values stay as they are."""
    if isinstance(when, datetime) and when.tzinfo is not None and tz is not None:
        return when.astimezone(tz).replace(tzinfo=None)
    return when


def _ymd(when: When) -> str:
    return f"{when.year:04d}-{when.month:02d}-{when.day:02d}"


class Zmanim:
    """Halachic times for one location and one date.

    ``when`` is the local wall-clock time at the location. A plain ``date``
    means midnight. The time of day only affects ``is_shabbat`` / ``is_yom_tov``.
    """

    def __init__(self, city_info: CityInfo, when: Optional[When] = None):
        self.latitude = city_info.latitude
        self.longitude = city_info.longitude
        self.country = city_info.country
        self.city = city_info.city
        self.timezone = city_info.timezone
        self.dst = city_info.dst
        self.elevation = city_info.elevation or 0
        self.candle_minutes = city_info.candle_minutes
        self.timezone_info: Optional[TimezoneResult] = None
        self._tz = _zone(city_info.timezone_name, self.timezone)

        when = _local(when if when is not None else datetime.now(), self._tz)
        self._day = date(when.year, when.month, when.day)
        is_israel = self._is_israel_city()

        alos = self._sun_times(106.1)  # 16.1° below the horizon
        tefillin_deg = city_info.tefillin_deg if city_info.tefillin_deg is not None else (11.5 if is_israel else 10.2)
        tefillin = self._sun_times(90 + tefillin_deg)

        std = self._sun_times(sunrise_zenith(self.elevation))
        shaa = (std.sunset - std.sunrise) / 12  # shaah zmanis GRA
        shaa_min1 = shaa if math.isnan(shaa) else max(1, shaa)  # JS Math.max keeps NaN

        tzeis = self._sun_times(98.5)  # 8.5° below the horizon

        # Alter Rebbe / MGA: day from sunrise-72 to sunset+72
        alos72 = std.sunrise - 72 / 60
        shaa_mga = (std.sunset + 72 / 60 - alos72) / 12

        # Rabbeinu Tam: elevated sunset + 72 minutes
        elev = self._sun_times(elevated_zenith(self.elevation))

        enter, enter_unix, exit_, exit_unix = self._shabbos()

        # Shabbat / Yom Tov run from candle lighting on the erev to tzeis.
        ref_hours = when.hour + when.minute / 60 + when.second / 3600 if isinstance(when, datetime) else 0
        before_tzeis = ref_hours < tzeis.sunset
        after_candle_lighting = ref_hours >= elev.sunset - self.candle_minutes / 60
        tomorrow = self._day + timedelta(days=1)
        chutz = not is_israel

        is_shabbat = (calendar.is_shabbat(self._day) and before_tzeis) or (
            calendar.is_erev_shabbat(self._day) and after_candle_lighting
        )
        # A Yom Tov followed by another Yom Tov day does not end at its own tzeis.
        is_yom_tov = (
            calendar.is_yom_tov(self._day, chutz) and (calendar.is_yom_tov(tomorrow, chutz) or before_tzeis)
        ) or (calendar.is_erev_yom_tov(self._day) and after_candle_lighting)

        self._times = ZmanimTimes(
            alos_hashachar=_to_time(alos.sunrise),
            tefillin=_to_time(tefillin.sunrise),
            netz_hachama=_to_time(std.sunrise),
            krias_shema=_to_time(std.sunrise + shaa * 3, floor=True),
            sof_zman_shema_mga=_to_time(alos72 + shaa_mga * 3, floor=True),
            tefila=_to_time(std.sunrise + shaa * 4, floor=True),
            chatzos=_to_time(std.sunrise + shaa * 6),
            mincha_gedola=_to_time(std.sunrise + shaa * 6 + shaa_min1 / 2),
            plag_hamincha=_to_time(std.sunrise + shaa * 10.75, floor=True),
            shkiah=_to_time(std.sunset),
            shkiah_elevated=_to_time(elev.sunset),
            tzes_hakochavim=_to_time(tzeis.sunset),
            tzeis_rt=_to_time(elev.sunset + 72 / 60),
            shabbos_enter=enter,
            shabbos_enter_unix=enter_unix,
            shabbos_exit=exit_,
            shabbos_exit_unix=exit_unix,
            is_shabbat=is_shabbat,
            is_yom_tov=is_yom_tov,
            dst=self.dst,
            date=f"{_ymd(self._day)} 12:00:00",
        )

    def get_times(self) -> ZmanimTimes:
        return self._times

    # ─── constructors ────────────────────────────────────────────────────

    @classmethod
    def from_city_row(cls, row: CityRow, when: When) -> "Zmanim":
        return cls(cls.get_city_info_by_row(row, when), when)

    @classmethod
    def from_coordinates(
        cls,
        lat: float,
        lng: float,
        when: When,
        *,
        timezone_name: Optional[str] = None,
        elevation: Optional[float] = None,
        candle_minutes: Optional[int] = None,
        tefillin_deg: Optional[float] = None,
    ) -> "Zmanim":
        """Build from GPS coordinates; the timezone and DST are detected automatically."""
        if not -90 <= lat <= 90:
            raise ValueError(f"Latitude must be between -90 and 90, got {lat}")
        if not -180 <= lng <= 180:
            raise ValueError(f"Longitude must be between -180 and 180, got {lng}")
        if not isinstance(when, date):
            raise TypeError("when must be a date or datetime")
        if elevation is not None and elevation < 0:
            raise ValueError(f"Elevation must be >= 0, got {elevation}")

        name = timezone_name or guess_timezone_name(lat, lng)
        local = _local(when, _zone(name, 0) if name else None)
        tz = resolve_timezone(lat, lng, _ymd(local), name)

        is_israel = 29 <= lat <= 34 and 34 <= lng <= 36
        minutes = 18 if candle_minutes is None else candle_minutes
        if is_israel and not candle_minutes:
            jerusalem = 31.7 <= lat <= 31.85 and 35.1 <= lng <= 35.25
            minutes = 40 if jerusalem else 30

        info = CityInfo(
            latitude=lat,
            longitude=lng,
            country="Israel" if is_israel else "",
            city="",
            timezone=tz.offset,
            dst=tz.dst,
            candle_minutes=minutes,
            elevation=elevation or 0,
            tefillin_deg=tefillin_deg,
            timezone_name=tz.timezone_name,
        )
        z = cls(info, local)
        z.timezone_info = tz
        return z

    @staticmethod
    def get_city_info_by_row(row: CityRow, when: When) -> CityInfo:
        # JS uses the legacy alias "Israel"; new Linux systems do not ship it (tzdata-legacy).
        name = row.tz_name or ("Asia/Jerusalem" if row.country_en == "Israel" else row.city_en or "")
        try:
            local = _local(when, ZoneInfo(name))
            offset, dst = get_timezone_info(_ymd(local), name)
        except Exception:  # unknown zone name -> UTC, like the JS version
            offset, dst = 0, False

        if Zmanim.is_jerusalem(row):
            minutes = 40
        elif Zmanim.is_haifa(row) or Zmanim.is_israel(row):
            minutes = 30
        else:
            minutes = 18

        return CityInfo(
            latitude=row.latitude,
            longitude=row.longitude,
            country=row.country_en,
            city=row.city_en or "",
            timezone=offset,
            dst=dst,
            candle_minutes=minutes,
            elevation=row.elevation or 0,
            timezone_name=name,
        )

    @staticmethod
    def is_jerusalem(row: CityRow) -> bool:
        return (row.country_en, row.city_en) in {("Israel", "Jerusalem"), ("ישראל", "ירושלים")}

    @staticmethod
    def is_haifa(row: CityRow) -> bool:
        return (row.country_en, row.city_en) in {("Israel", "haifa"), ("ישראל", "חיפה")}

    @staticmethod
    def is_israel(row: CityRow) -> bool:
        return row.country_en in ("Israel", "ישראל")

    # ─── internals ───────────────────────────────────────────────────────

    def _is_israel_city(self) -> bool:
        return self.country in ("Israel", "ישראל")

    def _sun_times(self, zenith: float, day: Optional[date] = None) -> SunTimes:
        d = day or self._day
        tz = -11 if self.timezone == 13 else self.timezone
        return calc_sun_times(d.year, d.month, d.day, self.latitude, self.longitude, tz, zenith)

    def _shabbos(self) -> tuple[str, float, str, float]:
        """Candle lighting on the coming Friday and tzeis on the Saturday after it."""
        friday = self._day + timedelta(days=(4 - self._day.weekday()) % 7)
        saturday = friday + timedelta(days=1)
        # Candle lighting uses the elevated sunset
        enter = self._sun_times(elevated_zenith(self.elevation), friday).sunset - self.candle_minutes / 60
        exit_ = self._sun_times(98.5, saturday).sunset
        return _to_time(enter), self._unix(friday, enter), _to_time(exit_), self._unix(saturday, exit_)

    def _unix(self, day: date, v: float) -> float:
        if math.isnan(v):
            return math.nan
        total = math.floor(v * 3600 + 0.5)  # JS Math.round
        hour = math.floor(total / 3600)
        minute = math.floor(math.fmod(total, 3600) / 60)
        sec = int(math.fmod(total, 60))
        local = datetime(day.year, day.month, day.day) + timedelta(hours=hour, minutes=minute, seconds=sec)
        return math.floor(local.replace(tzinfo=self._tz).timestamp())
