"""Jean Meeus solar position algorithm for high-precision zmanim calculations.

Line-by-line port of src/solar.ts from the JS library. ``math.fmod`` is used
where JS uses ``%`` so that negative operands give the same result.
"""

import math
from typing import NamedTuple

D2R = math.pi / 180
R2D = 180 / math.pi
NAN = float("nan")


def julian_day(year: int, month: int, day: int) -> float:
    if month <= 2:
        year -= 1
        month += 12
    a = math.floor(year / 100)
    b = 2 - a + math.floor(a / 4)
    return math.floor(365.25 * (year + 4716)) + math.floor(30.6001 * (month + 1)) + day + b - 1524.5


def julian_century(jd: float) -> float:
    return (jd - 2451545.0) / 36525.0


def _sun_mean_long(t: float) -> float:
    return math.fmod(math.fmod(280.46646 + t * (36000.76983 + t * 0.0003032), 360) + 360, 360)


def _sun_mean_anomaly(t: float) -> float:
    return math.fmod(math.fmod(357.52911 + t * (35999.05029 - t * 0.0001537), 360) + 360, 360)


def _eccentricity(t: float) -> float:
    return 0.016708634 - t * (0.000042037 + t * 0.0000001267)


def _sun_eq_of_center(t: float) -> float:
    m = _sun_mean_anomaly(t) * D2R
    return (
        math.sin(m) * (1.914602 - t * (0.004817 + t * 0.000014))
        + math.sin(2 * m) * (0.019993 - t * 0.000101)
        + math.sin(3 * m) * 0.000289
    )


def _sun_apparent_long(t: float) -> float:
    omega = 125.04 - 1934.136 * t
    return _sun_mean_long(t) + _sun_eq_of_center(t) - 0.00569 - 0.00478 * math.sin(omega * D2R)


def _obliquity_corr(t: float) -> float:
    sec = 21.448 - t * (46.815 + t * (0.00059 - t * 0.001813))
    mean_obliq = 23 + (26 + sec / 60) / 60
    omega = 125.04 - 1934.136 * t
    return mean_obliq + 0.00256 * math.cos(omega * D2R)


def solar_declination(t: float) -> float:
    return math.asin(math.sin(_obliquity_corr(t) * D2R) * math.sin(_sun_apparent_long(t) * D2R)) * R2D


def equation_of_time(t: float) -> float:
    """Equation of time in minutes."""
    obliq = _obliquity_corr(t) * D2R
    l0 = _sun_mean_long(t) * D2R
    e = _eccentricity(t)
    m = _sun_mean_anomaly(t) * D2R
    y = math.tan(obliq / 2)
    y *= y
    eot = (
        y * math.sin(2 * l0)
        - 2 * e * math.sin(m)
        + 4 * e * y * math.sin(m) * math.cos(2 * l0)
        - 0.5 * y * y * math.sin(4 * l0)
        - 1.25 * e * e * math.sin(2 * m)
    )
    return 4 * eot * R2D


def hour_angle_deg(lat: float, dec: float, zenith: float) -> float:
    """Hour angle in degrees, or NaN when the sun never reaches ``zenith``."""
    lat_rad = lat * D2R
    dec_rad = dec * D2R
    denom = math.cos(lat_rad) * math.cos(dec_rad)
    if abs(denom) < 1e-12:
        return NAN
    cos_ha = (math.cos(zenith * D2R) - math.sin(lat_rad) * math.sin(dec_rad)) / denom
    if abs(cos_ha) > 1:
        return NAN
    return math.acos(cos_ha) * R2D


def elevation_dip(h: float) -> float:
    """Geometric dip angle in degrees for an observer at height ``h`` meters."""
    if h <= 0:
        return 0
    return math.acos(6371000 / (6371000 + h)) * R2D


def pressure_at_elevation(h: float) -> float:
    """Atmospheric pressure at elevation ``h`` (meters) in hPa."""
    return 1013.25 * (1 - 2.25577e-5 * h) ** 5.25588


def sunrise_zenith(h: float) -> float:
    """Standard sunrise/sunset zenith (90°50' at sea level), refraction scaled by pressure."""
    semi_diameter = 16 / 60
    sea_level_refraction = 34 / 60
    if h <= 0:
        return 90 + semi_diameter + sea_level_refraction
    pressure_ratio = pressure_at_elevation(h) / 1013.25
    return 90 + semi_diameter + sea_level_refraction * pressure_ratio


def elevated_zenith(h: float) -> float:
    """Zenith for "elevated" sunset (observer at ``h``, horizon at sea level)."""
    return 90 + 50 / 60 + elevation_dip(h)


class SunTimes(NamedTuple):
    sunrise: float  # decimal hours, local time
    sunset: float


def calc_sun_times(
    year: int, month: int, day: int, lat: float, lon: float, tz: float, zenith: float
) -> SunTimes:
    jd = julian_day(year, month, day)

    # First pass: at local solar noon
    approx_noon_ut = 12 - tz - lon / 15
    t0 = julian_century(jd + approx_noon_ut / 24)
    eot0 = equation_of_time(t0)
    ha0 = hour_angle_deg(lat, solar_declination(t0), zenith)
    if math.isnan(ha0):
        return SunTimes(NAN, NAN)
    noon0 = 720 - 4 * lon - eot0 + tz * 60
    rise0 = (noon0 - ha0 * 4) / 60
    set0 = (noon0 + ha0 * 4) / 60

    # Second pass: refine at the actual event times
    tr = julian_century(jd + (rise0 - tz) / 24)
    eot_r = equation_of_time(tr)
    ha_r = hour_angle_deg(lat, solar_declination(tr), zenith)

    ts = julian_century(jd + (set0 - tz) / 24)
    eot_s = equation_of_time(ts)
    ha_s = hour_angle_deg(lat, solar_declination(ts), zenith)

    if math.isnan(ha_r) or math.isnan(ha_s):
        return SunTimes(rise0, set0)

    noon_r = 720 - 4 * lon - eot_r + tz * 60
    noon_s = 720 - 4 * lon - eot_s + tz * 60
    return SunTimes((noon_r - ha_r * 4) / 60, (noon_s + ha_s * 4) / 60)
