"""Port of tests/timezone.test.ts and tests/timezone-unresolvable.test.ts."""

import pytest

from jewish_zmanim import timezone as tzmod
from jewish_zmanim.timezone import get_timezone_info, get_timezone_info_from_name, guess_timezone_name, resolve_timezone


@pytest.mark.parametrize(
    "lat, lng, expected",
    [(31.7683, 35.2137, "Asia/Jerusalem"), (40.7128, -74.006, "America/New_York"),
     (-33.8688, 151.2093, "Australia/Sydney"), (0, 0, "Etc/GMT")],
)
def test_guess_timezone_name(lat, lng, expected):
    assert guess_timezone_name(lat, lng) == expected


@pytest.mark.parametrize("lat, lng", [(91, 0), (0, 999)])
def test_guess_out_of_range(lat, lng):
    with pytest.raises(ValueError):
        guess_timezone_name(lat, lng)


@pytest.mark.parametrize(
    "date_str, zone, offset, dst, label",
    [
        ("2026-02-13", "Asia/Jerusalem", 2, False, "שעון חורף"),
        ("2026-07-15", "Asia/Jerusalem", 3, True, "שעון קיץ"),
        ("2026-02-13", "America/New_York", -5, False, "Standard Time"),
        ("2026-07-15", "America/New_York", -4, True, "Summer Time"),
        ("2026-01-15", "Australia/Sydney", 11, True, "Summer Time"),
        ("2026-07-15", "Australia/Sydney", 10, False, "Standard Time"),
        ("2026-01-15", "Asia/Kolkata", 5.5, False, "Standard Time"),
        ("2026-07-15", "Asia/Kolkata", 5.5, False, "Standard Time"),
    ],
)
def test_timezone_info_from_name(date_str, zone, offset, dst, label):
    info = get_timezone_info_from_name(date_str, zone)
    assert (info.offset, info.dst, info.dst_label) == (offset, dst, label)


def test_resolve_from_coordinates():
    info = resolve_timezone(31.7683, 35.2137, "2026-02-13")
    assert (info.timezone_name, info.offset, info.dst) == ("Asia/Jerusalem", 2, False)


def test_resolve_explicit_name_wins():
    info = resolve_timezone(31.7683, 35.2137, "2026-02-13", "America/New_York")
    assert (info.timezone_name, info.offset) == ("America/New_York", -5)


def test_resolve_open_ocean():
    info = resolve_timezone(0, 0, "2026-02-13")
    assert (info.timezone_name, info.offset) == ("Etc/GMT", 0)


def test_unresolvable_coordinates(monkeypatch):
    monkeypatch.setattr(tzmod, "guess_timezone_name", lambda lat, lng: None)
    with pytest.raises(ValueError, match=r"Cannot determine timezone for coordinates \(12\.34, 56\.78\)"):
        tzmod.resolve_timezone(12.34, 56.78, "2026-02-13")
    assert tzmod.resolve_timezone(12.34, 56.78, "2026-02-13", "Asia/Jerusalem").offset == 2


@pytest.mark.parametrize(
    "date_str, zone, offset, dst",
    [("2026-02-13", "Asia/Jerusalem", 2, False), ("2026-07-15", "Asia/Jerusalem", 3, True),
     ("2026-02-13", "America/New_York", -5, False), ("2026-07-15", "America/New_York", -4, True)],
)
def test_legacy_get_timezone_info(date_str, zone, offset, dst):
    assert get_timezone_info(date_str, zone) == (offset, dst)


@pytest.mark.parametrize("lat, lng", [(31.7771, 35.3088), (31.6967, 35.115), (32.1046, 35.1745), (31.9038, 35.2034)])
def test_judea_and_samaria_use_israel_time(lat, lng):
    assert guess_timezone_name(lat, lng) == "Asia/Jerusalem"
