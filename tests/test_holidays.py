"""Port of tests/holidays.test.ts."""

from datetime import date, datetime

from city_infos import CITY_INFOS

from jewish_zmanim import Zmanim

JLM = CITY_INFOS["jerusalemSummer"]
NY = CITY_INFOS["newYorkInfo"]


def flags(info, when):
    t = Zmanim(info, when).get_times()
    return t.is_shabbat, t.is_yom_tov


def test_saturday_is_shabbat():
    assert flags(JLM, date(2026, 7, 18)) == (True, False)


def test_weekday_is_neither():
    assert flags(JLM, date(2026, 7, 15)) == (False, False)


def test_shabbat_ends_at_tzeis():
    assert flags(JLM, datetime(2026, 7, 18, 23))[0] is False
    assert flags(JLM, datetime(2026, 7, 18, 9))[0] is True


def test_erev_shabbat_after_candle_lighting():
    assert flags(JLM, datetime(2026, 7, 17, 6))[0] is False
    assert flags(JLM, datetime(2026, 7, 17, 23))[0] is True


def test_yom_kippur_is_yom_tov():
    assert flags(JLM, date(2026, 9, 21))[1] is True


def test_erev_yom_tov_after_candle_lighting():
    assert flags(JLM, datetime(2026, 9, 11, 6))[1] is False
    assert flags(JLM, datetime(2026, 9, 11, 23))[1] is True


def test_two_day_yom_tov_continues_into_the_night():
    assert flags(JLM, datetime(2026, 9, 12, 23))[1] is True


def test_last_day_of_yom_tov_ends_at_tzeis():
    assert flags(JLM, datetime(2026, 9, 13, 23))[1] is False
    assert flags(JLM, datetime(2026, 9, 13, 9))[1] is True


def test_diaspora_second_day():
    simchat_torah = date(2026, 10, 4)
    assert flags(NY, simchat_torah)[1] is True
    assert flags(JLM, simchat_torah)[1] is False
