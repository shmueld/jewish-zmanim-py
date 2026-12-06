"""Port of tests/zmanim.test.ts."""

import math
from datetime import date, datetime

import pytest
from city_infos import CITY_INFOS

from jewish_zmanim import CityInfo, CityRow, Zmanim


def minutes(t: str) -> int:
    h, m, _ = (int(x) for x in t.split(":"))
    return h * 60 + m


def seconds(t: str) -> int:
    h, m, s = (int(x) for x in t.split(":"))
    return h * 3600 + m * 60 + s


def times(info: str, d: str):
    return Zmanim(CITY_INFOS[info], date.fromisoformat(d)).get_times()


# ─── static methods ──────────────────────────────────────────────────────

@pytest.mark.parametrize(
    "row, jerusalem, haifa, israel",
    [
        (CityRow(31.77, 35.21, "Israel", "Jerusalem"), True, False, True),
        (CityRow(31.77, 35.21, "ישראל", "ירושלים"), True, False, True),
        (CityRow(32.08, 34.78, "Israel", "Tel Aviv"), False, False, True),
        (CityRow(32.79, 34.99, "Israel", "haifa"), False, True, True),
        (CityRow(32.79, 34.99, "ישראל", "חיפה"), False, True, True),
        (CityRow(40, -74, "United States"), False, False, False),
    ],
)
def test_city_checks(row, jerusalem, haifa, israel):
    assert Zmanim.is_jerusalem(row) is jerusalem
    assert Zmanim.is_haifa(row) is haifa
    assert Zmanim.is_israel(row) is israel


@pytest.mark.parametrize(
    "row, expected",
    [
        (CityRow(31.77, 35.21, "Israel", "Jerusalem"), 40),
        (CityRow(32.79, 34.99, "Israel", "haifa"), 30),
        (CityRow(32.08, 34.78, "Israel", "Tel Aviv"), 30),
        (CityRow(40.71, -74.0, "United States", tz_name="America/New_York"), 18),
    ],
)
def test_candle_minutes_by_row(row, expected):
    assert Zmanim.get_city_info_by_row(row, date(2024, 6, 15)).candle_minutes == expected


def test_invalid_tz_name_falls_back_to_utc():
    row = CityRow(10, 20, "Nowhere", "Nowhere", "Invalid/Zone")
    info = Zmanim.get_city_info_by_row(row, date(2026, 2, 13))
    assert (info.timezone, info.dst, info.candle_minutes) == (0, False, 18)


def test_missing_tz_name_and_city_falls_back():
    z = Zmanim.from_city_row(CityRow(40.71, -74.0, "United States"), date(2024, 6, 15))
    assert z.timezone == 0


# ─── time calculations ───────────────────────────────────────────────────

def test_jerusalem_winter_range():
    t = times("jerusalemWinter", "2024-01-15")
    assert 6 * 60 < minutes(t.netz_hachama) < 7 * 60 + 30
    assert 16 * 60 + 30 < minutes(t.shkiah) < 17 * 60 + 30


def test_jerusalem_summer_range():
    t = times("jerusalemSummer", "2024-06-21")
    assert 5 * 60 < minutes(t.netz_hachama) < 6 * 60
    assert 19 * 60 < minutes(t.shkiah) < 20 * 60 + 30


def test_new_york_winter_range():
    t = times("newYorkInfo", "2024-01-15")
    assert 6 * 60 + 30 < minutes(t.netz_hachama) < 8 * 60
    assert 16 * 60 < minutes(t.shkiah) < 17 * 60 + 30


def test_time_order():
    t = times("jerusalemElev", "2024-03-20")
    order = [t.alos_hashachar, t.tefillin, t.netz_hachama, t.krias_shema, t.tefila, t.chatzos,
             t.mincha_gedola, t.plag_hamincha, t.shkiah, t.shkiah_elevated, t.tzes_hakochavim]
    values = [minutes(x) for x in order]
    assert values == sorted(values) and len(set(values)) == len(values)


def test_shabbos_enter_and_exit():
    t = times("jerusalemWinter", "2024-03-20")
    assert 15 * 60 < minutes(t.shabbos_enter) < 20 * 60
    assert minutes(t.shabbos_exit) > minutes(t.shabbos_enter)


def test_tel_aviv_sunrise_after_jerusalem():
    assert minutes(times("telAvivSummer", "2024-06-15").netz_hachama) >= minutes(
        times("jerusalemSummer", "2024-06-15").netz_hachama
    )


def test_get_times_types():
    t = times("jerusalemWinter", "2024-03-20")
    assert isinstance(t.netz_hachama, str) and isinstance(t.dst, bool) and isinstance(t.date, str)
    assert t.date == "2024-03-20 12:00:00"


def test_constructor_without_date():
    assert isinstance(Zmanim(CITY_INFOS["jerusalemWinter"]).get_times().netz_hachama, str)


def test_timezone_13_wraps_to_minus_11():
    samoa = CityInfo(-13.8, -172.1, "Samoa", "Apia", 13, False, 18)
    minus11 = CityInfo(-13.8, -172.1, "Samoa", "Apia", -11, False, 18)
    d = date(2024, 6, 15)
    assert Zmanim(samoa, d).get_times().netz_hachama == Zmanim(minus11, d).get_times().netz_hachama


def test_polar_day_gives_nan():
    svalbard = CityInfo(78.22, 15.65, "Norway", "Longyearbyen", 2, True, 18)
    t = Zmanim(svalbard, date(2026, 6, 21)).get_times()
    assert t.netz_hachama == "NaN:NaN:NaN"
    assert math.isnan(t.shabbos_enter_unix)


# ─── accuracy vs MyZmanim (values copied from the JS tests) ──────────────

MYZMANIM = [
    ("jerusalemElev", "2026-02-08", "alos_hashachar", "5:13:45", 30),
    ("jerusalemElev", "2026-02-08", "tefillin", "5:35:40", 30),
    ("jerusalemElev", "2026-02-08", "netz_hachama", "6:27:36", 30),
    ("jerusalemElev", "2026-02-08", "krias_shema", "9:10:32", 30),
    ("jerusalemElev", "2026-02-08", "tefila", "10:04:51", 30),
    ("jerusalemElev", "2026-02-08", "chatzos", "11:53:28", 30),
    ("jerusalemElev", "2026-02-08", "mincha_gedola", "12:23:28", 30),
    ("jerusalemElev", "2026-02-08", "plag_hamincha", "16:11:27", 30),
    ("jerusalemElev", "2026-02-08", "shkiah", "17:19:21", 30),
    ("jerusalemElev", "2026-02-08", "tzes_hakochavim", "17:56:54", 30),
    ("safedElev", "2026-02-13", "alos_hashachar", "5:09:26", 30),
    ("safedElev", "2026-02-13", "tefillin", "5:31:32", 30),
    ("safedElev", "2026-02-13", "netz_hachama", "6:23:44", 30),
    ("safedElev", "2026-02-13", "krias_shema", "9:08:04", 30),
    ("safedElev", "2026-02-13", "chatzos", "11:52:24", 30),
    ("safedElev", "2026-02-13", "shkiah", "17:21:04", 30),
    ("safedElev", "2026-02-13", "tzes_hakochavim", "17:58:47", 30),
    ("safedElev", "2026-02-13", "shabbos_enter", "16:55:20", 30),
    ("brooklynInfo", "2026-02-08", "alos_hashachar", "5:35:32", 5),
    ("brooklynInfo", "2026-02-08", "tefillin", "6:06:59", 5),
    ("brooklynInfo", "2026-02-08", "netz_hachama", "6:58:07", 5),
    ("brooklynInfo", "2026-02-08", "krias_shema", "9:34:10", 5),
    ("brooklynInfo", "2026-02-08", "tefila", "10:26:11", 5),
    ("brooklynInfo", "2026-02-08", "chatzos", "12:10:13", 5),
    ("brooklynInfo", "2026-02-08", "mincha_gedola", "12:40:13", 5),
    ("brooklynInfo", "2026-02-08", "plag_hamincha", "16:17:17", 5),
    ("brooklynInfo", "2026-02-08", "shkiah", "17:22:18", 5),
    ("brooklynInfo", "2026-02-08", "tzes_hakochavim", "18:04:19", 5),
    ("brooklynInfo", "2026-02-13", "alos_hashachar", "5:30:08", 5),
    ("brooklynInfo", "2026-02-13", "tefillin", "6:01:25", 5),
    ("brooklynInfo", "2026-02-13", "netz_hachama", "6:52:04", 5),
    ("brooklynInfo", "2026-02-13", "krias_shema", "9:31:09", 5),
    ("brooklynInfo", "2026-02-13", "chatzos", "12:10:14", 5),
    ("brooklynInfo", "2026-02-13", "plag_hamincha", "16:22:06", 5),
    ("brooklynInfo", "2026-02-13", "shkiah", "17:28:24", 5),
    ("brooklynInfo", "2026-02-13", "tzes_hakochavim", "18:10:00", 5),
    ("brooklynInfo", "2026-02-13", "shabbos_enter", "17:10:24", 5),
    ("parisInfo", "2026-02-08", "alos_hashachar", "6:34:55", 10),
    ("parisInfo", "2026-02-08", "tefillin", "7:11:07", 10),
    ("parisInfo", "2026-02-08", "netz_hachama", "8:10:35", 10),
    ("parisInfo", "2026-02-08", "krias_shema", "10:37:51", 10),
    ("parisInfo", "2026-02-08", "chatzos", "13:05:08", 10),
    ("parisInfo", "2026-02-08", "shkiah", "17:59:42", 10),
    ("parisInfo", "2026-02-08", "tzes_hakochavim", "18:48:39", 10),
    ("parisInfo", "2026-02-13", "alos_hashachar", "6:27:39", 10),
    ("parisInfo", "2026-02-13", "tefillin", "7:03:40", 10),
    ("parisInfo", "2026-02-13", "netz_hachama", "8:02:25", 10),
    ("parisInfo", "2026-02-13", "krias_shema", "10:33:48", 10),
    ("parisInfo", "2026-02-13", "chatzos", "13:05:11", 10),
    ("parisInfo", "2026-02-13", "shkiah", "18:07:58", 10),
    ("parisInfo", "2026-02-13", "tzes_hakochavim", "18:56:18", 10),
    ("parisInfo", "2026-02-13", "shabbos_enter", "17:49:58", 10),
    ("beitShemeshInfo", "2026-02-08", "alos_hashachar", "5:14:38", 10),
    ("beitShemeshInfo", "2026-02-08", "tefillin", "5:36:33", 10),
    ("beitShemeshInfo", "2026-02-08", "netz_hachama", "6:28:19", 10),
    ("beitShemeshInfo", "2026-02-08", "krias_shema", "9:11:20", 10),
    ("beitShemeshInfo", "2026-02-08", "chatzos", "11:54:22", 10),
    ("beitShemeshInfo", "2026-02-08", "shkiah", "17:20:27", 10),
    ("beitShemeshInfo", "2026-02-08", "tzes_hakochavim", "17:57:50", 10),
    ("beitShemeshInfo", "2026-02-13", "alos_hashachar", "5:10:53", 10),
    ("beitShemeshInfo", "2026-02-13", "tefillin", "5:32:41", 10),
    ("beitShemeshInfo", "2026-02-13", "netz_hachama", "6:24:03", 10),
    ("beitShemeshInfo", "2026-02-13", "chatzos", "11:54:25", 10),
    ("beitShemeshInfo", "2026-02-13", "shkiah", "17:24:47", 10),
    ("beitShemeshInfo", "2026-02-13", "tzes_hakochavim", "18:01:52", 10),
    ("beitShemeshInfo", "2026-02-13", "shabbos_enter", "16:47:18", 15),
    ("modiinInfo", "2026-02-08", "alos_hashachar", "5:14:38", 5),
    ("modiinInfo", "2026-02-08", "tefillin", "5:36:35", 5),
    ("modiinInfo", "2026-02-08", "netz_hachama", "6:28:22", 5),
    ("modiinInfo", "2026-02-08", "krias_shema", "9:11:19", 5),
    ("modiinInfo", "2026-02-08", "chatzos", "11:54:17", 5),
    ("modiinInfo", "2026-02-08", "shkiah", "17:20:13", 5),
    ("modiinInfo", "2026-02-08", "tzes_hakochavim", "17:57:35", 5),
    ("modiinInfo", "2026-02-13", "alos_hashachar", "5:10:52", 5),
    ("modiinInfo", "2026-02-13", "netz_hachama", "6:24:04", 5),
    ("modiinInfo", "2026-02-13", "chatzos", "11:54:19", 5),
    ("modiinInfo", "2026-02-13", "shkiah", "17:24:36", 5),
    ("modiinInfo", "2026-02-13", "tzes_hakochavim", "18:01:40", 5),
    ("modiinInfo", "2026-02-13", "shabbos_enter", "16:54:36", 5),
    ("maalehAdumimInfo", "2026-02-08", "alos_hashachar", "5:13:25", 5),
    ("maalehAdumimInfo", "2026-02-08", "tefillin", "5:37:44", 5),
    ("maalehAdumimInfo", "2026-02-08", "netz_hachama", "6:27:03", 5),
    ("maalehAdumimInfo", "2026-02-08", "krias_shema", "9:10:05", 5),
    ("maalehAdumimInfo", "2026-02-08", "chatzos", "11:53:08", 5),
    ("maalehAdumimInfo", "2026-02-08", "shkiah", "17:19:14", 5),
    ("maalehAdumimInfo", "2026-02-08", "tzes_hakochavim", "17:56:33", 5),
    ("maalehAdumimInfo", "2026-02-13", "alos_hashachar", "5:09:39", 5),
    ("maalehAdumimInfo", "2026-02-13", "tefillin", "5:33:51", 5),
    ("maalehAdumimInfo", "2026-02-13", "netz_hachama", "6:22:47", 5),
    ("maalehAdumimInfo", "2026-02-13", "chatzos", "11:53:11", 5),
    ("maalehAdumimInfo", "2026-02-13", "shkiah", "17:23:35", 5),
    ("maalehAdumimInfo", "2026-02-13", "tzes_hakochavim", "18:00:36", 5),
    ("maalehAdumimInfo", "2026-02-13", "shabbos_enter", "16:53:35", 5),
    ("haifaInfo", "2026-02-08", "alos_hashachar", "5:15:24", 10),
    ("haifaInfo", "2026-02-08", "tefillin", "5:37:34", 10),
    ("haifaInfo", "2026-02-08", "netz_hachama", "6:29:54", 10),
    ("haifaInfo", "2026-02-08", "krias_shema", "9:12:10", 10),
    ("haifaInfo", "2026-02-08", "chatzos", "11:54:27", 10),
    ("haifaInfo", "2026-02-08", "shkiah", "17:19:00", 10),
    ("haifaInfo", "2026-02-08", "tzes_hakochavim", "17:56:46", 10),
    ("haifaInfo", "2026-02-13", "alos_hashachar", "5:11:28", 10),
    ("haifaInfo", "2026-02-13", "netz_hachama", "6:25:26", 10),
    ("haifaInfo", "2026-02-13", "chatzos", "11:54:29", 10),
    ("haifaInfo", "2026-02-13", "shkiah", "17:23:32", 10),
    ("haifaInfo", "2026-02-13", "tzes_hakochavim", "18:01:00", 10),
    ("haifaInfo", "2026-02-13", "shabbos_enter", "16:53:32", 10),
    ("londonInfo", "2026-02-08", "alos_hashachar", "5:45:56", 10),
    ("londonInfo", "2026-02-08", "tefillin", "6:24:10", 10),
    ("londonInfo", "2026-02-08", "netz_hachama", "7:27:15", 10),
    ("londonInfo", "2026-02-08", "krias_shema", "9:51:06", 10),
    ("londonInfo", "2026-02-08", "chatzos", "12:14:58", 10),
    ("londonInfo", "2026-02-08", "shkiah", "17:02:41", 10),
    ("londonInfo", "2026-02-08", "tzes_hakochavim", "17:54:40", 10),
    ("melbourneInfo", "2026-02-09", "alos_hashachar", "5:15:44", 10),
    ("melbourneInfo", "2026-02-09", "tefillin", "5:50:38", 10),
    ("melbourneInfo", "2026-02-09", "netz_hachama", "6:42:31", 10),
    ("melbourneInfo", "2026-02-09", "krias_shema", "10:08:15", 10),
    ("melbourneInfo", "2026-02-09", "chatzos", "13:33:59", 10),
    ("melbourneInfo", "2026-02-09", "plag_hamincha", "18:59:43", 10),
    ("melbourneInfo", "2026-02-09", "shkiah", "20:25:27", 10),
    ("melbourneInfo", "2026-02-09", "tzes_hakochavim", "21:07:31", 10),
    ("melbourneInfo", "2026-02-13", "alos_hashachar", "5:21:34", 10),
    ("melbourneInfo", "2026-02-13", "netz_hachama", "6:47:00", 10),
    ("melbourneInfo", "2026-02-13", "chatzos", "13:33:59", 10),
    ("melbourneInfo", "2026-02-13", "shkiah", "20:20:59", 10),
    ("melbourneInfo", "2026-02-13", "tzes_hakochavim", "21:02:32", 10),
    ("melbourneInfo", "2026-02-13", "shabbos_enter", "20:02:59", 10),
    ("miamiInfo", "2026-02-08", "alos_hashachar", "5:51:05", 5),
    ("miamiInfo", "2026-02-08", "tefillin", "6:17:43", 5),
    ("miamiInfo", "2026-02-08", "netz_hachama", "7:00:36", 5),
    ("miamiInfo", "2026-02-08", "krias_shema", "9:47:50", 5),
    ("miamiInfo", "2026-02-08", "chatzos", "12:35:05", 5),
    ("miamiInfo", "2026-02-08", "plag_hamincha", "16:59:52", 5),
    ("miamiInfo", "2026-02-08", "shkiah", "18:09:34", 5),
    ("miamiInfo", "2026-02-08", "tzes_hakochavim", "18:44:43", 5),
    ("miamiInfo", "2026-02-13", "alos_hashachar", "5:48:13", 5),
    ("miamiInfo", "2026-02-13", "netz_hachama", "6:57:16", 5),
    ("miamiInfo", "2026-02-13", "chatzos", "12:35:06", 5),
    ("miamiInfo", "2026-02-13", "shkiah", "18:12:56", 5),
    ("miamiInfo", "2026-02-13", "tzes_hakochavim", "18:47:49", 5),
    ("miamiInfo", "2026-02-13", "shabbos_enter", "17:54:56", 5),
    ("beerShevaInfo", "2026-02-08", "alos_hashachar", "5:15:06", 5),
    ("beerShevaInfo", "2026-02-08", "tefillin", "5:36:54", 5),
    ("beerShevaInfo", "2026-02-08", "netz_hachama", "6:28:19", 5),
    ("beerShevaInfo", "2026-02-08", "krias_shema", "9:11:44", 5),
    ("beerShevaInfo", "2026-02-08", "chatzos", "11:55:09", 5),
    ("beerShevaInfo", "2026-02-08", "shkiah", "17:22:01", 5),
    ("beerShevaInfo", "2026-02-08", "tzes_hakochavim", "17:59:07", 5),
    ("beerShevaInfo", "2026-02-13", "alos_hashachar", "5:11:25", 5),
    ("beerShevaInfo", "2026-02-13", "netz_hachama", "6:24:08", 5),
    ("beerShevaInfo", "2026-02-13", "chatzos", "11:55:12", 5),
    ("beerShevaInfo", "2026-02-13", "shkiah", "17:26:16", 5),
    ("beerShevaInfo", "2026-02-13", "tzes_hakochavim", "18:03:05", 5),
    ("beerShevaInfo", "2026-02-13", "shabbos_enter", "17:06:16", 5),
    ("eilatInfo", "2026-02-08", "alos_hashachar", "5:13:19", 5),
    ("eilatInfo", "2026-02-08", "tefillin", "5:34:46", 5),
    ("eilatInfo", "2026-02-08", "netz_hachama", "6:25:17", 5),
    ("eilatInfo", "2026-02-08", "krias_shema", "9:09:53", 5),
    ("eilatInfo", "2026-02-08", "chatzos", "11:54:30", 5),
    ("eilatInfo", "2026-02-08", "shkiah", "17:23:44", 5),
    ("eilatInfo", "2026-02-08", "tzes_hakochavim", "18:00:11", 5),
    ("eilatInfo", "2026-02-13", "alos_hashachar", "5:09:54", 5),
    ("eilatInfo", "2026-02-13", "netz_hachama", "6:21:23", 5),
    ("eilatInfo", "2026-02-13", "chatzos", "11:54:33", 5),
    ("eilatInfo", "2026-02-13", "shkiah", "17:27:43", 5),
    ("eilatInfo", "2026-02-13", "tzes_hakochavim", "18:03:53", 5),
    ("eilatInfo", "2026-02-13", "shabbos_enter", "16:57:43", 5),
    ("sarcellesInfo", "2026-02-08", "alos_hashachar", "6:34:47", 10),
    ("sarcellesInfo", "2026-02-08", "tefillin", "7:11:05", 10),
    ("sarcellesInfo", "2026-02-08", "netz_hachama", "8:10:43", 10),
    ("sarcellesInfo", "2026-02-08", "chatzos", "13:04:56", 10),
    ("sarcellesInfo", "2026-02-08", "shkiah", "17:59:10", 10),
    ("sarcellesInfo", "2026-02-08", "tzes_hakochavim", "18:48:16", 10),
    ("sarcellesInfo", "2026-02-13", "alos_hashachar", "6:27:29", 10),
    ("sarcellesInfo", "2026-02-13", "netz_hachama", "8:02:30", 10),
    ("sarcellesInfo", "2026-02-13", "chatzos", "13:04:59", 10),
    ("sarcellesInfo", "2026-02-13", "shkiah", "18:07:29", 10),
    ("sarcellesInfo", "2026-02-13", "tzes_hakochavim", "18:55:57", 10),
    ("sarcellesInfo", "2026-02-13", "shabbos_enter", "17:49:29", 10),
    ("kiryatMalachiInfo", "2026-02-13", "alos_hashachar", "5:11:50", 5),
    ("kiryatMalachiInfo", "2026-02-13", "tefillin", "5:33:38", 5),
    ("kiryatMalachiInfo", "2026-02-13", "netz_hachama", "6:24:55", 5),
    ("kiryatMalachiInfo", "2026-02-13", "krias_shema", "9:10:09", 5),
    ("kiryatMalachiInfo", "2026-02-13", "sof_zman_shema_mga", "8:34:09", 5),
    ("kiryatMalachiInfo", "2026-02-13", "tefila", "10:05:13", 5),
    ("kiryatMalachiInfo", "2026-02-13", "chatzos", "11:55:23", 5),
    ("kiryatMalachiInfo", "2026-02-13", "plag_hamincha", "16:17:00", 5),
    ("kiryatMalachiInfo", "2026-02-13", "shkiah", "17:25:51", 5),
    ("kiryatMalachiInfo", "2026-02-13", "shabbos_enter", "16:55:51", 5),
    ("kiryatMalachiInfo", "2026-02-13", "tzeis_rt", "18:37:51", 5),
    ("brooklynInfo", "2026-02-13", "krias_shema", "9:31:10", 5),
    ("brooklynInfo", "2026-02-13", "sof_zman_shema_mga", "8:55:10", 5),
    ("brooklynInfo", "2026-02-13", "tefila", "10:24:11", 5),
    ("brooklynInfo", "2026-02-13", "chatzos", "12:10:14", 5),
    ("brooklynInfo", "2026-02-13", "plag_hamincha", "16:22:04", 5),
    ("brooklynInfo", "2026-02-13", "tzeis_rt", "18:40:21", 5),
    ("jerusalemElev", "2026-02-08", "krias_shema", "9:10:32", 30),
    ("jerusalemElev", "2026-02-08", "sof_zman_shema_mga", "8:34:32", 30),
    ("jerusalemElev", "2026-02-08", "tefila", "10:04:51", 30),
    ("jerusalemElev", "2026-02-08", "chatzos", "11:53:28", 30),
    ("jerusalemElev", "2026-02-08", "plag_hamincha", "16:11:27", 30),
    ("jerusalemElev", "2026-02-08", "tzeis_rt", "18:35:38", 30),
    ("londonInfo", "2026-02-13", "tefillin", "6:16:00", 10),
    ("londonInfo", "2026-02-13", "krias_shema", "9:46:39", 10),
    ("londonInfo", "2026-02-13", "sof_zman_shema_mga", "9:10:39", 10),
    ("londonInfo", "2026-02-13", "tefila", "10:36:07", 10),
    ("londonInfo", "2026-02-13", "chatzos", "12:15:03", 10),
    ("londonInfo", "2026-02-13", "plag_hamincha", "16:10:01", 10),
    ("londonInfo", "2026-02-13", "shabbos_enter", "16:53:55", 10),
    ("londonInfo", "2026-02-13", "tzeis_rt", "18:23:52", 10),
    ("melbourneInfo", "2026-02-13", "krias_shema", "10:10:29", 10),
    ("melbourneInfo", "2026-02-13", "sof_zman_shema_mga", "9:34:29", 10),
    ("melbourneInfo", "2026-02-13", "tefila", "11:18:19", 10),
    ("melbourneInfo", "2026-02-13", "chatzos", "13:33:59", 10),
    ("melbourneInfo", "2026-02-13", "mincha_gedola", "14:07:54", 10),
    ("melbourneInfo", "2026-02-13", "plag_hamincha", "18:56:11", 10),
    ("melbourneInfo", "2026-02-13", "tzeis_rt", "21:32:59", 10),
]

@pytest.mark.parametrize("info, day, field, expected, tolerance", MYZMANIM)
def test_accuracy_vs_myzmanim(info, day, field, expected, tolerance):
    actual = getattr(times(info, day), field)
    assert abs(seconds(actual) - seconds(expected)) <= tolerance, f"{actual} vs {expected}"


# ─── from_coordinates ────────────────────────────────────────────────────

@pytest.mark.parametrize(
    "lat, lng, kwargs",
    [(91, 35, {}), (-91, 35, {}), (31, 181, {}), (31, -181, {}), (31, 35, {"elevation": -1})],
)
def test_from_coordinates_validation(lat, lng, kwargs):
    with pytest.raises(ValueError):
        Zmanim.from_coordinates(lat, lng, date(2024, 6, 15), **kwargs)


def test_from_coordinates_rejects_non_date():
    with pytest.raises(TypeError):
        Zmanim.from_coordinates(31, 35, "2024-06-15")


def test_from_coordinates_jerusalem_candle_minutes():
    z = Zmanim.from_coordinates(31.78, 35.22, date(2026, 2, 13))
    assert z.candle_minutes == 40
    assert z.timezone_info.timezone_name == "Asia/Jerusalem"


def test_from_coordinates_rest_of_israel_candle_minutes():
    assert Zmanim.from_coordinates(32.08, 34.78, date(2026, 2, 13)).candle_minutes == 30


def test_from_coordinates_non_israel():
    z = Zmanim.from_coordinates(40.71, -74.0, date(2024, 6, 15), timezone_name="America/New_York")
    assert z.country == ""
    assert isinstance(z.get_times().netz_hachama, str)


def test_from_coordinates_options_match_city_info():
    info = CITY_INFOS["maalehAdumimInfo"]
    d = date(2026, 2, 8)
    t_from = Zmanim.from_coordinates(info.latitude, info.longitude, d, timezone_name="Asia/Jerusalem",
                                     candle_minutes=30, tefillin_deg=11).get_times()
    t_direct = Zmanim(info, d).get_times()
    assert (t_from.tefillin, t_from.netz_hachama) == (t_direct.tefillin, t_direct.netz_hachama)


def test_from_city_row_matches_constructor():
    row = CityRow(31.77, 35.21, "Israel", "Jerusalem")
    d = date(2026, 2, 13)
    a = Zmanim.from_city_row(row, d).get_times()
    b = Zmanim(Zmanim.get_city_info_by_row(row, d), d).get_times()
    assert (a.netz_hachama, a.shabbos_enter) == (b.netz_hachama, b.shabbos_enter)


def test_aware_datetime_is_converted_to_location_time():
    from zoneinfo import ZoneInfo

    row = CityRow(31.77, 35.21, "Israel", "Jerusalem")
    # Friday 2026-07-17 17:00 UTC = 20:00 in Jerusalem, after candle lighting
    aware = datetime(2026, 7, 17, 17, 0, tzinfo=ZoneInfo("UTC"))
    assert Zmanim.from_city_row(row, aware).get_times().is_shabbat
    assert not Zmanim.from_city_row(row, datetime(2026, 7, 17, 17, 0)).get_times().is_shabbat
