"""Differential test: the Python port must reproduce the JS library's output.

golden/golden.json.gz is made by golden/generate.mjs from the pinned JS
library. Times may differ by at most 1 second (floating-point rounding at a
second boundary); everything else must be equal.

Known JS bug: on some DST change days (Israel, Melbourne) the JS offset
depends on the host machine's timezone. For those cases the generator also
stores ``hostUtc``, the JS result on a UTC host, which is the correct one.
The port must match it. The epoch fields are skipped there, because JS
computes them in host-local time.
"""

import gzip
import json
import math
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import pytest

from jewish_zmanim import Zmanim, cities

GOLDEN = Path(__file__).resolve().parent.parent / "golden" / "golden.json.gz"
TOLERANCE_S = 1

# JS field name -> Python field name
FIELDS = {
    "alosHashachar": "alos_hashachar",
    "tefillin": "tefillin",
    "netzHachama": "netz_hachama",
    "kriasShema": "krias_shema",
    "sofZmanShemaMGA": "sof_zman_shema_mga",
    "tefila": "tefila",
    "chatzos": "chatzos",
    "minchaGedola": "mincha_gedola",
    "plagHamincha": "plag_hamincha",
    "shkiah": "shkiah",
    "shkiahElevated": "shkiah_elevated",
    "tzesHakochavim": "tzes_hakochavim",
    "tzeisRT": "tzeis_rt",
    "shabbosEnter": "shabbos_enter",
    "shabbosEnterUnix": "shabbos_enter_unix",
    "shabbosExit": "shabbos_exit",
    "shabbosExitUnix": "shabbos_exit_unix",
    "isShabbat": "is_shabbat",
    "isYomTov": "is_yom_tov",
    "DST": "dst",
    "date": "date",
}
OPTS = {"timezoneName": "timezone_name", "elevation": "elevation", "candleMinutes": "candle_minutes", "tefillinDeg": "tefillin_deg"}
JS_CITY_KEYS = {"unitedStates": "united_states", "unitedKingdom": "united_kingdom", "telAviv": "tel_aviv",
                "beitShemesh": "beit_shemesh", "maalehAdumim": "maaleh_adumim", "beerSheva": "beer_sheva",
                "kiryatMalachi": "kiryat_malachi", "newYork": "new_york"}


def _load():
    with gzip.open(GOLDEN, "rt", encoding="utf-8") as f:
        data = json.load(f)
    groups = defaultdict(list)
    for case in data["cases"]:
        groups[f"{case['kind']}:{case['city']}"].append(case)
    return groups


GROUPS = _load()


def _seconds(t: str) -> int:
    h, m, s = (int(x) for x in t.split(":"))
    return h * 3600 + m * 60 + s


def _diff(js, py):
    """None when equal (within tolerance), else a short description."""
    if isinstance(js, str) and " " not in js and js.count(":") == 2:  # "H:MM:SS", not the date field
        if "NaN" in js or "NaN" in py:
            return None if js == py else f"{js} != {py}"
        d = abs(_seconds(js) - _seconds(py))
        return None if d <= TOLERANCE_S else f"{js} != {py} ({d}s)"
    if js is None:  # JS NaN serializes as null
        return None if isinstance(py, float) and math.isnan(py) else f"null != {py}"
    if isinstance(js, bool) or isinstance(js, str):
        return None if js == py else f"{js!r} != {py!r}"
    return None if abs(js - py) <= TOLERANCE_S else f"{js} != {py}"


def _run(case):
    when = datetime.fromisoformat(case["when"])
    if case["kind"] == "row":
        country, key = (JS_CITY_KEYS.get(k, k) for k in case["city"].split("."))
        return Zmanim.from_city_row(cities[country][key], when), None
    opts = {OPTS[k]: v for k, v in case["opts"].items()}
    z = Zmanim.from_coordinates(case["lat"], case["lng"], when, **opts)
    return z, z.timezone_info


def compare(case):
    """Compare one golden case. Returns rows of (field, js, py, status).

    status: "equal", "1s" (within tolerance), "skipped" (epoch on a host-dependent
    DST day) or "mismatch".
    """
    z, tz = _run(case)
    times = z.get_times()
    expected = case.get("hostUtc", case["out"])
    rows = []
    for js_key, py_key in FIELDS.items():
        js, py = expected[js_key], getattr(times, py_key)
        if "hostUtc" in case and js_key.endswith("Unix"):
            status = "skipped"
        elif _diff(js, py) is not None:
            status = "mismatch"
        elif js is None or js == py:
            status = "equal"
        else:
            status = "1s"
        rows.append((js_key, js, py, status))
    if tz is not None:
        # The zone *name* may differ (geo-tz merges equal zones, e.g. Reykjavik -> Africa/Abidjan);
        # the offset and DST state must not.
        for key in ("offset", "dst"):
            js, py = case["tz"][key], getattr(tz, key)
            rows.append((f"tz.{key}", js, py, "equal" if js == py else "mismatch"))
        rows.append(("tz.name", case["tz"]["timezoneName"], tz.timezone_name, "info"))
    return rows


@pytest.mark.parametrize("group", sorted(GROUPS))
def test_matches_js(group):
    problems = []
    off_by_one = 0
    for case in GROUPS[group]:
        for field, js, py, status in compare(case):
            if status == "mismatch":
                problems.append(f"{case['when']} {field}: {js!r} != {py!r}")
            off_by_one += status == "1s"

    total = len(GROUPS[group]) * len(FIELDS)
    print(f"{group}: {total} values, {off_by_one} differ by 1s, {len(problems)} mismatches")
    assert not problems, f"{len(problems)} mismatches, first 20:\n" + "\n".join(problems[:20])
