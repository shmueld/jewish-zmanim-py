"""Port of tests/solar.test.ts."""

import math

from jewish_zmanim.solar import (
    calc_sun_times, elevated_zenith, elevation_dip, equation_of_time, hour_angle_deg,
    julian_century, julian_day, pressure_at_elevation, solar_declination, sunrise_zenith,
)


def test_julian_day_and_century_j2000():
    assert math.isclose(julian_day(2000, 1, 1), 2451544.5, abs_tol=1e-6)
    assert math.isclose(julian_century(2451545.0), 0, abs_tol=1e-8)


def test_declination_and_equation_of_time_ranges():
    t = julian_century(julian_day(2026, 2, 8))
    assert -90 < solar_declination(t) < 90
    assert -30 < equation_of_time(t) < 30


def test_hour_angle():
    assert 0 < hour_angle_deg(0, 0, 90) < 180
    assert math.isnan(hour_angle_deg(90, 0, 90))


def test_elevation_helpers():
    assert elevation_dip(0) == 0 and elevation_dip(-10) == 0 and elevation_dip(1000) > 0
    assert math.isclose(pressure_at_elevation(0), 1013.25, abs_tol=0.1)
    assert pressure_at_elevation(3000) < pressure_at_elevation(0)
    assert math.isclose(sunrise_zenith(0), 90 + 50 / 60, abs_tol=1e-4)
    assert sunrise_zenith(2000) < sunrise_zenith(0)
    assert math.isclose(elevated_zenith(0), 90 + 50 / 60, abs_tol=1e-6)
    assert elevated_zenith(1000) > elevated_zenith(0)


def test_calc_sun_times_jerusalem():
    res = calc_sun_times(2026, 2, 8, 31.7683, 35.2137, 2, sunrise_zenith(650))
    assert 6 < res.sunrise < 7
    assert 16.5 < res.sunset < 18


def test_calc_sun_times_impossible_geometry():
    res = calc_sun_times(2026, 2, 8, 0, 0, 0, 0)
    assert math.isnan(res.sunrise) and math.isnan(res.sunset)
