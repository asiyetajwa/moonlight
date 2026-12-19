"""Shipping zones and rates by weight."""
from dataclasses import dataclass

ZONES = {
    "domestic": {"US"},
    "europe": {"DE", "FR", "NL", "GB", "IE", "ES", "IT"},
    "africa": {"KE", "UG", "TZ", "NG", "ZA"},
}


def zone_for(country):
    for zone, countries in ZONES.items():
        if country in countries:
            return zone
    return "rest_of_world"


@dataclass
class RateBand:
    max_grams: int
    price_minor: int


RATE_TABLE = {
    "domestic": [RateBand(500, 500), RateBand(2000, 900), RateBand(10000, 1800)],
    "europe": [RateBand(500, 1400), RateBand(2000, 2600), RateBand(10000, 5200)],
    "africa": [RateBand(500, 1600), RateBand(2000, 3000), RateBand(10000, 6400)],
    "rest_of_world": [RateBand(500, 2000), RateBand(2000, 3800), RateBand(10000, 7600)],
}

FREE_SHIPPING_MINOR = {"domestic": 7500}
HEAVY_SURCHARGE_PER_KG_MINOR = 400


def quote(country, weight_grams, subtotal_minor):
    zone = zone_for(country.upper())
    threshold = FREE_SHIPPING_MINOR.get(zone)
    if threshold is not None and subtotal_minor >= threshold:
        return 0
    bands = RATE_TABLE[zone]
    for band in bands:
        if weight_grams <= band.max_grams:
            return band.price_minor
    extra_kg = -(-(weight_grams - bands[-1].max_grams) // 1000)
    return bands[-1].price_minor + extra_kg * HEAVY_SURCHARGE_PER_KG_MINOR


def delivery_days(country):
    return {"domestic": (2, 4), "europe": (5, 9), "africa": (6, 12)}.get(zone_for(country.upper()), (8, 20))
