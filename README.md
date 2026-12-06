# jewish-zmanim (Python)

Python port of the TypeScript library
[jewish-zmanim](https://github.com/Shmulik-Kravitz/jewish-zmanim) by Shmulik Kravitz (MIT).
It calculates the daily halachic times (זמנים): alos hashachar, misheyakir, netz,
sof zman krias shema and tefila (GRA and Alter Rebbe / MGA), chatzos, mincha gedola,
plag hamincha, shkiah, tzeis hakochavim, Rabbeinu Tam, and Shabbos candle lighting / havdalah.

The port follows JS version **1.0.6**. A differential test checks it against the JS
library on about 28,000 cases (see [Testing](#testing)).

## Installation

```bash
pip install git+https://github.com/shmueld/jewish-zmanim-py
```

Requires Python 3.10+. Dependencies: `pyluach` (Hebrew calendar), `timezonefinder`
(timezone from coordinates), and `tzdata` on Windows.

## Usage

### From a built-in city

```python
from datetime import date
from jewish_zmanim import Zmanim, cities

t = Zmanim.from_city_row(cities["israel"]["jerusalem"], date(2026, 2, 8)).get_times()

t.netz_hachama     # "6:27:37"  sunrise
t.krias_shema      # "9:10:33"  latest Shema (GRA / Baal HaTanya)
t.chatzos          # "11:53:31"
t.shkiah           # "17:19:25" sunset
t.tzes_hakochavim  # "17:56:56" nightfall (8.5°)
t.shabbos_enter    # "16:47:58" candle lighting (40 min in Yerushalayim)
```

### From GPS coordinates

```python
z = Zmanim.from_coordinates(31.7683, 35.2137, date(2026, 7, 15))
z.timezone_info  # TimezoneResult(timezone_name='Asia/Jerusalem', offset=3.0, dst=True, ...)

Zmanim.from_coordinates(31.7683, 35.2137, date(2026, 2, 8),
    timezone_name="Asia/Jerusalem",  # override the auto-detected zone
    elevation=800,                   # meters
    candle_minutes=40,
    tefillin_deg=11.5)
```

### Shabbat and Yom Tov flags

`is_shabbat` and `is_yom_tov` follow the halachic day (candle lighting on the erev to tzeis).
Give a `datetime` to use the time of day. A plain `date` means midnight.

```python
from datetime import datetime
Zmanim.from_city_row(cities["israel"]["jerusalem"], datetime(2026, 7, 17, 19, 30)).get_times().is_shabbat  # True
```

A naive `datetime` is the local wall-clock time at the location. An aware `datetime`
is converted to the location's timezone.

## Names: JS → Python

| JS | Python |
|----|--------|
| `Zmanim.fromCityRow(row, date)` | `Zmanim.from_city_row(row, when)` |
| `Zmanim.fromCoordinates(lat, lng, date, {timezoneName, elevation, candleMinutes, tefillinDeg})` | `Zmanim.from_coordinates(lat, lng, when, timezone_name=, elevation=, candle_minutes=, tefillin_deg=)` |
| `z.getTimes()` | `z.get_times()` (a `ZmanimTimes` dataclass) |
| `z.timezoneInfo` | `z.timezone_info` |
| `cities.unitedStates.newYork` | `cities["united_states"]["new_york"]` |
| `CityInfo.min` | `CityInfo.candle_minutes` |
| fields `alosHashachar`, `tzeisRT`, `sofZmanShemaMGA`, `DST`, ... | `alos_hashachar`, `tzeis_rt`, `sof_zman_shema_mga`, `dst`, ... |
| `RangeError` | `ValueError` |

## Differences from the JS library

The JS library builds dates in the timezone of the machine that runs it. The port uses
the timezone of the location. Because of this:

- **DST change days.** In Israel and Melbourne, on the day the clock changes, the JS
  offset can be wrong by 1 hour when the machine is in the same timezone as the location.
  The port gives the correct offset (the same result as JS on a UTC machine).
- **`shabbos_enter_unix` / `shabbos_exit_unix`** are calculated in the location's
  timezone, not the machine's.
- **Timezone from coordinates.** `timezonefinder` and the JS `geo-tz` use different
  boundary data. In Judea and Samaria `timezonefinder` returns `Asia/Hebron`; the port
  changes it to `Asia/Jerusalem`. For Israeli towns (Maaleh Adumim, Beitar Illit, Efrat,
  Ariel) this is the same as JS. For Palestinian towns (Ramallah, Hebron city) JS gives
  `Asia/Hebron` and the port gives `Asia/Jerusalem`. To get Palestinian time, give
  `timezone_name="Asia/Hebron"`. Some zones also get another name with the same rules
  (Reykjavik → `Atlantic/Reykjavik` instead of `Africa/Abidjan`).

These JS behaviors are kept on purpose, so that the results stay the same:

- In `from_city_row`, `dst` means "the offset is not the 1 January offset". In the
  southern hemisphere (Melbourne) it is therefore `True` in winter.
- `shabbos_enter` and `shabbos_exit` use the UTC offset of the requested day, also when
  the coming Shabbat is after a DST change.
- In polar day or night, the times that do not occur are `"NaN:NaN:NaN"` and the epoch
  fields are `float("nan")`.

## Testing

```bash
python -m venv .venv
.venv/Scripts/pip install -e ".[test]"   # Linux/macOS: .venv/bin/pip
.venv/Scripts/pytest -q
```

The suite has two parts:

1. **Ported JS unit tests** (`test_zmanim.py`, `test_solar.py`, `test_timezone.py`,
   `test_holidays.py`). These include the 217 reference values from MyZmanim that the
   JS tests use.
2. **Golden differential test** (`test_golden.py`). `golden/golden.json.gz` holds the
   output of the JS library (pinned to version 1.0.6) for:
   - all 17 built-in cities, every day of 2025–2026 (all DST change days), and for 5 of
     them also at 09:00, 18:30 and 23:00 (Shabbat / Yom Tov flags)
   - 14 coordinate cases for every day of 2026: options, half-hour offsets, southern
     hemisphere, and polar latitudes (Tromsø, Svalbard)

   Every field must be equal. Times can differ by at most 1 second (today there is no
   difference at all).

### HTML report: JS vs Python

```bash
.venv/Scripts/pytest tests/test_report.py -s
```

This writes `reports/golden_report.html` (not in git). It shows totals, one row per
group, and for each group a table with the JS value above the Python value where they
differ. The tables show the 1st and 15th of each month, every DST change day, and every
case that is not exactly equal. The test fails if there is a mismatch.

To make the golden data again (for example after a new JS release: change the version
in `golden/package.json` first):

```bash
cd golden
npm install
node generate.mjs
```

## Credits

Original JavaScript library: [jewish-zmanim](https://github.com/Shmulik-Kravitz/jewish-zmanim)
by Shmulik Kravitz, MIT license. Its author credits Yitzhak Cohen for his work.

## License

MIT. See [LICENSE](LICENSE).
