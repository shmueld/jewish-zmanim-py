"""Built-in cities. Port of src/cities.ts."""

from .zmanim import CityRow

cities: dict[str, dict[str, CityRow]] = {
    "israel": {
        "jerusalem": CityRow(31.7683, 35.2137, "Israel", "Jerusalem", elevation=650),
        "tel_aviv": CityRow(32.0853, 34.7818, "Israel", "Tel Aviv"),
        "haifa": CityRow(32.794, 34.9896, "Israel", "haifa"),
        "safed": CityRow(32.9646, 35.496, "Israel", "Safed", elevation=570),
        "beit_shemesh": CityRow(31.7514, 34.9886, "Israel", "Beit Shemesh", elevation=205),
        "modiin": CityRow(31.8978, 35.0104, "Israel", "Modiin", elevation=300),
        "maaleh_adumim": CityRow(31.7771, 35.3088, "Israel", "Maaleh Adumim", elevation=430),
        "beer_sheva": CityRow(31.2518, 34.7913, "Israel", "Beer Sheva"),
        "eilat": CityRow(29.5577, 34.9519, "Israel", "Eilat"),
        "kiryat_malachi": CityRow(31.7326, 34.7449, "Israel", "Kiryat Malachi"),
    },
    "united_states": {
        "new_york": CityRow(40.7128, -74.006, "United States", "New York", "America/New_York"),
        "brooklyn": CityRow(40.6782, -73.9442, "United States", "Brooklyn", "America/New_York"),
        "miami": CityRow(25.7617, -80.1918, "United States", "Miami", "America/New_York"),
    },
    "france": {
        "paris": CityRow(48.8566, 2.3522, "France", "Paris", "Europe/Paris"),
        "sarcelles": CityRow(48.9955, 2.3808, "France", "Sarcelles", "Europe/Paris"),
    },
    "united_kingdom": {
        "london": CityRow(51.5074, -0.1278, "United Kingdom", "London", "Europe/London"),
    },
    "australia": {
        "melbourne": CityRow(-37.8136, 144.9631, "Australia", "Melbourne", "Australia/Melbourne"),
    },
}
