"""CA-04 (FC-85): the walking route to my safe point.

Acceptance criteria:
- The route comes from the approved evacuation plan.
- Walking time and distance are shown.
- The route stays outside the flood zone.
"""

from copy import deepcopy

import pytest
from django.contrib.gis.geos import LineString, Polygon

from apps.community import evacuation
from apps.community.geo import distance_m, walking_minutes
from apps.community.sample_data import ROUTES
from apps.monitoring import services
from apps.places.models import Village

pytestmark = pytest.mark.django_db


@pytest.fixture
def routes(monkeypatch):
    """The sample routes, free to change in one test."""
    copy = deepcopy(ROUTES)
    monkeypatch.setattr(evacuation, "ROUTES", copy)
    return copy


def test_the_route_of_the_approved_plan(get, badswat):
    answer = get(badswat, "route").json()

    assert answer["safe_point"] == {
        "name": "Badswat school ground",
        "lat": 36.688,
        "lng": 73.601,
        "capacity": 400,
    }
    route = answer["route"]
    assert (route["name"], route["approved_on"]) == ("Upper school path", "2026-11-20")
    assert route["line"]["type"] == "LineString"
    assert answer["text"] == "Follow the marked path. Do not cross the river."
    assert answer["is_sample"] is True


def test_walking_time_and_distance_are_shown(get, badswat):
    route = get(badswat, "route").json()["route"]

    assert route["distance_m"] == pytest.approx(570, abs=15)
    assert route["walking_minutes"] == 11
    assert route["minutes_available"] == 11 + 14  # the time margin of the plan


@pytest.mark.parametrize(("metres", "minutes"), [(650, 12), (0, 0), (56, 2)])
def test_walking_minutes_are_rounded_up(metres, minutes):
    assert walking_minutes(metres) == minutes


def test_the_distance_on_the_ground():
    """One degree of latitude is about 111.2 km."""
    assert distance_m((73, 36), (73, 37)) == pytest.approx(111_195, rel=0.001)


def test_a_plan_that_is_not_approved_gives_no_route(get, village, no_plan):
    no_plan("Tildas")
    answer = get(village("Tildas"), "route").json()

    assert (answer["safe_point"], answer["route"]) == (None, None)
    assert answer["text"].startswith("No approved route")


def test_a_village_without_a_plan(get, gupis, routes):
    del routes["Gupis"]

    assert get(gupis, "route").json()["route"] is None


def test_a_route_through_the_flood_zone_is_never_given(get, badswat, routes):
    routes["Badswat"]["line"].insert(1, (73.593, 36.690))

    answer = get(badswat, "route").json()

    assert (answer["safe_point"], answer["route"]) == (None, None)


def test_every_pilot_village_has_an_approved_route(get):
    for place in Village.objects.filter(valley__is_pilot=True).select_related("valley"):
        assert get(place, "route").json()["route"], place.name


@pytest.mark.parametrize("name", list(ROUTES))
def test_the_sample_routes_are_usable(village, name):
    """They start in the village, end at the safe point and stay outside the flood zone."""
    place, route = village(name), ROUTES[name]
    plan = next(row for row in services.evacuation(place.valley.name) if row["village"] == name)
    point = next(
        row
        for row in services.shelter_rows(place.valley.name)
        if row["name"] == plan["assembly_point"]
    )

    assert route["line"][0] == pytest.approx((place.location.x, place.location.y))
    assert route["line"][-1] == pytest.approx((point["lng"], point["lat"]))
    assert LineString(route["line"]).disjoint(Polygon(route["flood_zone"]))
