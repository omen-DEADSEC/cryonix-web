"""LM-10 (FC-34): lakes ranked by danger.

Acceptance criteria:
- The rank uses lake size and growth, dam type, slope above the lake and people downstream.
- The factors behind each score are shown.
"""

import pytest

from apps.lakes.fetching import fetch_images
from apps.lakes.hazard import hazard_factors, rank_valley
from apps.lakes.models import Lake

from .factories import at, measure

pytestmark = pytest.mark.django_db


def points(lake, area_ha):
    return {factor.key: factor.points for factor in hazard_factors(lake, area_ha)}


def scores():
    return dict(Lake.objects.values_list("code", "hazard_score"))


def test_five_factors_of_20_points(badswat):
    assert points(badswat, 18.4) == {"size": 18, "growth": 10, "dam": 20, "slope": 20, "people": 20}


def test_every_factor_has_a_limit(badswat):
    assert points(badswat, 90)["size"] == 20
    assert points(badswat, 90)["growth"] == 20
    assert points(badswat, 10)["growth"] == 0  # smaller than its past maximum


@pytest.mark.parametrize(
    ("dam_type", "expected"),
    [("Moraine-dammed", 20), ("Ice-contact", 15), ("Bedrock-dammed", 5), ("Not known", 10)],
)
def test_the_dam_type_counts(badswat, dam_type, expected):
    badswat.dam_type = dam_type

    assert points(badswat, 18.4)["dam"] == expected


def test_what_is_not_known_counts_half(badswat):
    badswat.people_downstream = None
    badswat.notes.all().delete()

    factors = {factor.key: factor for factor in hazard_factors(badswat, 18.4)}

    assert (factors["people"].points, factors["people"].value) == (10, "Not known yet")
    assert (factors["slope"].points, factors["slope"].value) == (10, "Not known yet")


def test_the_sample_values_are_what_the_rules_give(ghizer, chitral):
    before = dict(Lake.objects.values_list("code", "hazard_rank"))
    stored = scores()

    rank_valley(ghizer)
    rank_valley(chitral)

    assert scores() == stored
    assert dict(Lake.objects.values_list("code", "hazard_rank")) == before


def test_the_highest_score_is_rank_1(ghizer, tildas):
    tildas.people_downstream = 5000
    tildas.dam_type = "Moraine-dammed"
    tildas.save()
    tildas.notes.filter(subject="slope").update(state="moving")
    measure(tildas, at(12, 20), 21)

    rank_valley(ghizer)

    ranks = Lake.objects.filter(valley=ghizer).order_by("hazard_rank")
    assert [lake.code for lake in ranks] == ["L-003", "L-001", "L-002"]
    assert ranks[0].hazard_score == 100


def test_a_lake_without_a_result_comes_last(ghizer, badswat):
    badswat.measurements.all().delete()

    rank_valley(ghizer)

    badswat.refresh_from_db()
    assert (badswat.hazard_score, badswat.hazard_rank) == (0, 3)


def test_the_daily_job_ranks_the_lakes(fake_source):
    Lake.objects.update(hazard_score=0, hazard_rank=9)
    fake_source.found = [  # every lake as it was seen last
        part for lake in Lake.objects.all() for part in lake.measurements.first().outline
    ]

    fetch_images(at(12, 22))

    assert scores()["L-001"] == 88
    assert Lake.objects.get(code="L-001").hazard_rank == 1


def test_the_factors_are_shown_with_the_score(client_for, officer):
    lake = client_for(officer).get("/api/monitoring/lakes/L-001/").json()

    assert [factor["name"] for factor in lake["hazard_factors"]] == [
        "Lake size",
        "Growth",
        "Dam type",
        "Slope above the lake",
        "People downstream",
    ]
    assert lake["hazard_factors"][4]["value"] == "1,180"
    assert sum(factor["points"] for factor in lake["hazard_factors"]) == lake["hazard_score"]


def test_a_lake_that_lost_all_its_water_keeps_its_other_points(ghizer, badswat):
    measure(badswat, at(12, 20), 0)

    rank_valley(ghizer)

    assert scores()["L-001"] == 60  # dam, slope and people
