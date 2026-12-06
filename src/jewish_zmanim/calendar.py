"""The four checks the library needs from the JS ``jewish-holidays`` package.

The Hebrew date comes from ``pyluach``. Month numbers: Nisan=1, Sivan=3,
Elul=6, Tishrei=7.
"""

from datetime import date

from pyluach.dates import HebrewDate

NISAN, SIVAN, ELUL, TISHREI = 1, 3, 6, 7

_YOM_TOV_ISRAEL = {(TISHREI, 1), (TISHREI, 2), (TISHREI, 10), (TISHREI, 15), (TISHREI, 22),
                   (NISAN, 15), (NISAN, 21), (SIVAN, 6)}
_YOM_TOV_CHUTZ_LAARETZ_ONLY = {(TISHREI, 16), (TISHREI, 23), (NISAN, 16), (NISAN, 22), (SIVAN, 7)}
_EREV_YOM_TOV = {(ELUL, 29), (TISHREI, 9), (TISHREI, 14), (TISHREI, 21), (NISAN, 14), (NISAN, 20), (SIVAN, 5)}


def _month_day(d: date) -> tuple[int, int]:
    h = HebrewDate.from_pydate(d)
    return h.month, h.day


def is_shabbat(d: date) -> bool:
    return d.weekday() == 5


def is_erev_shabbat(d: date) -> bool:
    return d.weekday() == 4


def is_yom_tov(d: date, chutz_laaretz: bool = False) -> bool:
    md = _month_day(d)
    return md in _YOM_TOV_ISRAEL or (chutz_laaretz and md in _YOM_TOV_CHUTZ_LAARETZ_ONLY)


def is_erev_yom_tov(d: date) -> bool:
    return _month_day(d) in _EREV_YOM_TOV
