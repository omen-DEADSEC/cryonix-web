"""Shelters near a village with their free places (CA-06)."""

from apps.monitoring import services
from apps.system_settings.services import load_settings

from .evacuation import village_route
from .geo import distance_m

NEAR_M = 15_000  # shelters farther away are not offered to somebody on foot

SHOWN = ("code", "name", "lat", "lng", "status", "capacity", "facilities")


def _shelter_row(shelter, village, route):
    """The walking route is known only to the safe point of the village; the distance to the
    other shelters is a straight line, so no walking time is given for them."""
    is_safe_point = (
        route["safe_point"] is not None and shelter["name"] == route["safe_point"]["name"]
    )
    if is_safe_point:
        metres, minutes = route["route"]["distance_m"], route["route"]["walking_minutes"]
    else:
        here = (village.location.x, village.location.y)
        metres, minutes = round(distance_m(here, (shelter["lng"], shelter["lat"]))), None
    return {
        **{key: shelter[key] for key in SHOWN},
        "people_inside": shelter["inside_now"],
        "free_places": shelter["free"],
        # False: the counter at the door is silent, the numbers can be old
        "is_counted_now": shelter["counter_online"],
        "is_safe_point": is_safe_point,
        "distance_m": metres,
        "walking_minutes": minutes,
    }


def _next_shelter(shelter, rows):
    """Where to go when this one is full: the nearest other shelter with free places."""
    other = next((row for row in rows if row is not shelter and row["free_places"] > 0), None)
    return {key: other[key] for key in ("code", "name", "free_places")} if other else None


def village_shelters(village):
    """The shelters near the village, the nearest first."""
    if village.location is None:
        return []
    route = village_route(village)
    shelters = services.shelters(village.valley.name, load_settings().shelter_filling_percent)
    rows = [_shelter_row(shelter, village, route) for shelter in shelters]
    rows = sorted(
        (row for row in rows if row["distance_m"] <= NEAR_M), key=lambda row: row["distance_m"]
    )
    return [{**row, "next_shelter": _next_shelter(row, rows)} for row in rows]
