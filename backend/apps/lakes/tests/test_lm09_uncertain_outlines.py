"""LM-09 (FC-33): how sure the outline of a lake is.

Acceptance criteria:
- Uncertain parts of the outline are marked on the map.
- A lake with low confidence carries the label "needs review".
"""

import pytest

from apps.lakes.agreement import compare_models, needs_review, polygons_of
from apps.lakes.mapping import map_image
from apps.lakes.models import Lake, SatelliteImage
from apps.lakes.sample_source import outlines
from apps.lakes.source import Water

from .factories import add_image, at, water

pytestmark = pytest.mark.django_db


def test_the_uncertain_part_is_what_only_some_models_call_water():
    small, large = water(73.5, 36.5, 100), water(73.5, 36.5, 150)

    result = compare_models([small, large])

    assert result.outline == small  # the best model draws the outline
    assert result.agreement_percent == round(100**2 / 150**2 * 100)
    assert result.uncertain.area == pytest.approx(large.area - small.area)


def test_models_that_agree_leave_nothing_uncertain():
    outline = water(73.5, 36.5)

    result = compare_models([outline, outline])

    assert (result.agreement_percent, result.uncertain) == (100, None)


def test_models_that_see_different_water_do_not_agree():
    result = compare_models([water(73.5, 36.5), water(73.6, 36.5)])

    assert result.agreement_percent == 0
    assert len(result.uncertain) == 2


def test_lines_where_outlines_touch_are_dropped():
    shape = water(73.5, 36.5)

    assert polygons_of(shape.boundary) is None


@pytest.mark.parametrize(("percent", "expected"), [(69, True), (70, False), (None, False)])
def test_low_confidence_needs_review(percent, expected):
    assert needs_review(percent) is expected


def test_the_mapping_saves_agreement_and_uncertain_parts(fake_source, ghizer, badswat):
    place = badswat.location
    fake_source.found = [
        compare_models([water(place.x, place.y, 200), water(place.x, place.y, 260)])
    ]

    map_image(add_image(ghizer, "S2", at(12, 20)))

    saved = badswat.measurements.first()
    assert saved.agreement_percent == 59
    assert saved.uncertain.geom_type == "MultiPolygon"


def test_a_lake_in_two_parts_is_as_certain_as_its_worst_part(fake_source, ghizer, badswat):
    place = badswat.location
    fake_source.found = [
        Water(water(place.x, place.y, 200), 95),
        Water(water(place.x + 0.0005, place.y, 200), 65, polygons_of(water(place.x, place.y, 50))),
    ]

    map_image(add_image(ghizer, "S2", at(12, 20)))

    saved = badswat.measurements.first()
    assert saved.agreement_percent == 65
    assert len(saved.uncertain) == 1


def test_the_lake_list_carries_the_label(client_for, officer, ghizer):
    rows = (
        client_for(officer).get("/api/monitoring/lakes/", {"valley": ghizer.pk}).json()["results"]
    )

    labels = {row["code"]: (row["agreement_percent"], row["needs_review"]) for row in rows}
    assert labels == {"L-001": (94, False), "L-002": (88, False), "L-003": (61, True)}


def test_the_lake_page_gets_the_uncertain_parts(client_for, officer):
    image = client_for(officer).get("/api/monitoring/lakes/L-003/").json()["images"][0]

    assert image["agreement_percent"] == 61
    assert image["uncertain"]["type"] == "MultiPolygon"


def test_one_model_gives_an_outline_without_agreement(client_for, officer, badswat):
    badswat.measurements.update(agreement_percent=None, uncertain=None)

    lake = client_for(officer).get("/api/monitoring/lakes/L-001/").json()

    assert (lake["agreement_percent"], lake["needs_review"]) == (None, False)
    assert lake["images"][0]["uncertain"] is None


def test_the_sample_source_goes_on_with_the_sample_history(ghizer):
    image = add_image(ghizer, SatelliteImage.Sensor.OPTICAL, at(12, 17))

    found = [item.agreement_percent for item in outlines(image)]

    history = [
        lake.measurements.first().agreement_percent
        for lake in Lake.objects.filter(valley=ghizer).order_by("code")
    ]
    assert found == [*history, None]  # the small pond at the end has one model
