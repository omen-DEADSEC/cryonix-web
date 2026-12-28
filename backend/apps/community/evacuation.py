"""The walking route from a village to its safe point (CA-04).

Only a route of an approved plan that stays outside the flood zone is given out; otherwise the
answer has no route and a general advice. The phone joins the route from where the person
stands: its position is never sent to the server.
"""

from django.contrib.gis.geos import LineString, Polygon

from apps.monitoring import services

from .geo import length_m, walking_minutes
from .sample_data import ROUTES

NO_ROUTE_TEXT = "No approved route for this village yet. Move uphill, away from the river."
FOLLOW_TEXT = "Follow the marked path. Do not cross the river."


def _plan_of(village):
    rows = services.evacuation(village.valley.name)
    return next((row for row in rows if row["village"] == village.name), None)


def _shelter_named(village, name):
    rows = services.shelter_rows(village.valley.name)
    return next((row for row in rows if row["name"] == name), None)


def _is_usable(route):
    """Approved, and no part of it in the flood zone."""
    if route is None or route["approved_on"] is None:
        return False
    return LineString(route["line"]).disjoint(Polygon(route["flood_zone"]))


def flood_zone(village):
    """GeoJSON of the ground that a flood can reach, or None when it is not known."""
    route = ROUTES.get(village.name)
    return {"type": "Polygon", "coordinates": [route["flood_zone"]]} if route else None


def village_route(village):
    """{"safe_point", "route", "text", "is_sample"}; both are None without a usable route."""
    plan, route = _plan_of(village), ROUTES.get(village.name)
    shelter = _shelter_named(village, plan["assembly_point"]) if plan else None
    answer = {
        "safe_point": None,
        "route": None,
        "text": NO_ROUTE_TEXT,
        "is_sample": services.IS_SAMPLE,
    }
    if shelter is None or not _is_usable(route):
        return answer

    metres = length_m(route["line"])
    minutes = walking_minutes(metres)
    answer["safe_point"] = {key: shelter[key] for key in ("name", "lat", "lng", "capacity")}
    answer["route"] = {
        "name": plan["route"],
        "approved_on": route["approved_on"],
        "line": {"type": "LineString", "coordinates": route["line"]},
        "distance_m": round(metres),
        "walking_minutes": minutes,
        # From the warning until the water arrives
        "minutes_available": minutes + plan["time_margin_min"],
    }
    answer["text"] = FOLLOW_TEXT
    return answer
