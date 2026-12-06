"""Port of tests/cityInfos.ts (fixed-offset CityInfo fixtures)."""

from jewish_zmanim import CityInfo


def _c(lat, lng, country, city, tz, dst, minutes, elevation=0, tefillin_deg=None):
    return CityInfo(lat, lng, country, city, tz, dst, minutes, elevation, tefillin_deg)


CITY_INFOS = {
    "jerusalemWinter": _c(31.7683, 35.2137, "Israel", "Jerusalem", 2, False, 40),
    "jerusalemSummer": _c(31.7683, 35.2137, "Israel", "Jerusalem", 3, True, 40),
    "telAvivSummer": _c(32.0853, 34.7818, "Israel", "Tel Aviv", 3, True, 23),
    "newYorkInfo": _c(40.7128, -74.006, "United States", "New York", -5, False, 18),
    "jerusalemElev": _c(31.7683, 35.2137, "Israel", "Jerusalem", 2, False, 40, 650),
    "safedElev": _c(32.9646, 35.496, "Israel", "Safed", 2, False, 30, 570),
    "brooklynInfo": _c(40.6782, -73.9442, "United States", "Brooklyn", -5, False, 18),
    "parisInfo": _c(48.8566, 2.3522, "France", "Paris", 1, False, 18),
    "beitShemeshInfo": _c(31.7514, 34.9886, "Israel", "Beit Shemesh", 2, False, 40, 205),
    "modiinInfo": _c(31.8978, 35.0104, "Israel", "Modiin", 2, False, 30),
    "maalehAdumimInfo": _c(31.7771, 35.3088, "Israel", "Maaleh Adumim", 2, False, 30, 0, 11),
    "haifaInfo": _c(32.794, 34.9896, "Israel", "Haifa", 2, False, 30),
    "londonInfo": _c(51.5074, -0.1278, "United Kingdom", "London", 0, False, 18),
    "melbourneInfo": _c(-37.8136, 144.9631, "Australia", "Melbourne", 11, True, 18),
    "miamiInfo": _c(25.7617, -80.1918, "United States", "Miami", -5, False, 18),
    "beerShevaInfo": _c(31.2518, 34.7913, "Israel", "Beer Sheva", 2, False, 20),
    "eilatInfo": _c(29.5577, 34.9519, "Israel", "Eilat", 2, False, 30),
    "sarcellesInfo": _c(48.9955, 2.3808, "France", "Sarcelles", 1, False, 18),
    "kiryatMalachiInfo": _c(31.7326, 34.7449, "Israel", "Kiryat Malachi", 2, False, 30),
}
