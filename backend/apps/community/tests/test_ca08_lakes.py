"""CA-08 (FC-89): the status of the lake above my village.

Acceptance criteria:
- A simple status with level and last update is shown, without technical data.
"""

import pytest

from apps.lakes.models import Lake

pytestmark = pytest.mark.django_db


def lakes(get, village):
    return get(village, "lakes").json()["results"]


def test_the_level_and_the_last_update(get, badswat):
    (lake,) = lakes(get, badswat)

    assert lake["name"] == "Badswat upper lake"
    assert (lake["level"], lake["level_name"]) == ("watch", "Watch")
    assert lake["updated_at"].startswith("2026-12")
    assert lake["is_directly_above"] is True


def test_there_is_no_technical_data(get, badswat):
    (lake,) = lakes(get, badswat)

    assert lake.keys() == {
        "name",
        "level",
        "level_name",
        "text",
        "updated_at",
        "is_directly_above",
    }
    assert not any(character.isdigit() for character in lake["text"])


@pytest.mark.parametrize(
    ("level", "name", "text"),
    [
        ("baseline", "Normal", "No change."),
        ("advisory", "Advisory", "Higher than its past maximum."),
        ("warning", "Warning", "Dangerous."),
    ],
)
def test_every_level_in_simple_words(get, village, level, name, text):
    Lake.objects.filter(code="L-003").update(level=level)

    (lake,) = lakes(get, village("Tildas"))

    assert lake["level_name"] == name
    assert lake["text"].startswith(text)


def test_a_normal_lake_that_grows(get, village):
    lake = Lake.objects.get(code="L-003")
    newest = lake.measurements.order_by("-image__acquired_at").first()
    newest.area_ha *= 1.05
    newest.save()

    assert lakes(get, village("Tildas"))[0]["text"] == "Growing slowly."


def test_a_village_with_no_known_lake_above_it_sees_the_valley(get, village):
    rows = lakes(get, village("Ishkoman"))

    assert [row["level"] for row in rows] == ["watch", "advisory", "baseline"]
    assert not any(row["is_directly_above"] for row in rows)


def test_it_works_without_internet_too(get, badswat):
    assert get(badswat).json()["lakes"] == lakes(get, badswat)


def test_how_often_the_levels_are_checked(get, badswat):
    assert "satellite pass" in get(badswat, "lakes").json()["text"]
