"""CA-06 (FC-87): shelters near me with free places.

Acceptance criteria:
- List and map show distance, capacity and people inside.
- The shelter page shows its facilities.
"""

import pytest

from apps.monitoring import sample_data
from apps.places.models import Village
from apps.system_settings.services import load_settings

pytestmark = pytest.mark.django_db


def shelters(get, village):
    return get(village, "shelters").json()["results"]


def fill(monkeypatch, name, inside):
    """Another number of people inside one shelter."""
    rows = [
        {**row, "inside_now": inside} if row["name"] == name else row
        for row in sample_data.SHELTERS
    ]
    monkeypatch.setattr(sample_data, "SHELTERS", rows)


def test_distance_capacity_and_people_inside(get, badswat):
    own = shelters(get, badswat)[0]

    assert (own["code"], own["name"]) == ("S-01", "Badswat school ground")
    assert (own["capacity"], own["people_inside"], own["free_places"]) == (400, 64, 336)
    assert (own["status"], own["is_counted_now"]) == ("open", True)
    assert own["distance_m"] == get(badswat, "route").json()["route"]["distance_m"]


def test_the_facilities_are_shown(get, badswat):
    assert shelters(get, badswat)[0]["facilities"] == ["Drinking water", "Toilets", "First aid"]


def test_every_shelter_has_a_place_on_the_map(get, badswat):
    for row in shelters(get, badswat):
        assert 36 < row["lat"] < 37
        assert 73 < row["lng"] < 74


def test_only_shelters_within_reach_the_nearest_first(get, badswat):
    """Tildas ridge is in the same valley, but about 50 km away."""
    rows = shelters(get, badswat)

    assert [row["code"] for row in rows] == ["S-01", "S-02"]
    assert rows[0]["distance_m"] < rows[1]["distance_m"] < 15_000


def test_a_walking_time_only_where_a_route_is_approved(get, badswat):
    own, other = shelters(get, badswat)

    assert (own["is_safe_point"], own["walking_minutes"]) == (True, 11)
    assert (other["is_safe_point"], other["walking_minutes"]) == (False, None)


def test_the_next_shelter_when_this_one_is_full(get, badswat, monkeypatch):
    fill(monkeypatch, "Badswat school ground", 400)

    own, other = shelters(get, badswat)

    assert (own["status"], own["free_places"]) == ("full", 0)
    assert own["next_shelter"] == {
        "code": "S-02",
        "name": "Immit jamatkhana hill",
        "free_places": 10,
    }
    assert other["next_shelter"] is None  # the only other one is full


def test_the_limit_for_filling_comes_from_the_settings_page(get, village):
    immit = village("Immit")
    assert shelters(get, immit)[0]["status"] == "filling"  # 140 of 150

    limits = load_settings()
    limits.shelter_filling_percent = 95
    limits.save()

    assert shelters(get, immit)[0]["status"] == "open"


def test_a_silent_counter_is_told(get, village):
    assert shelters(get, village("Tildas"))[0]["is_counted_now"] is False


def test_a_village_without_a_position(get, gupis):
    Village.objects.filter(pk=gupis.pk).update(location=None)

    assert shelters(get, gupis) == []


def test_the_shelters_are_kept_on_the_phone(get, badswat):
    assert get(badswat).json()["shelters"] == shelters(get, badswat)
