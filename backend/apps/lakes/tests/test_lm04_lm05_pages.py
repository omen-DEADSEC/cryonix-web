"""LM-04 (FC-28): all lakes on a map and in a list with their alert level.

Acceptance criteria (the web page sorts and filters these fields):
- Map and list show lake ID, area, last update and level.
- The list can be sorted and filtered by district, level and size.

LM-05 (FC-29): open a lake to see its area history and recent images.

Acceptance criteria:
- A chart shows the area against time with the past maximum marked.
- The latest images and outlines can be compared side by side.
- Notes on the glacier, the slope and the dam are shown.
"""

import pytest
from django.urls import reverse

from apps.lakes.models import Lake
from apps.lakes.services import lake_rows
from apps.organisations.models import Organisation

pytestmark = pytest.mark.django_db

LAKES_URL = reverse("monitoring:lakes")


def lake_url(code):
    return reverse("monitoring:lake", args=[code])


@pytest.fixture
def chitral_staff(staff_user, chitral):
    organisation = Organisation.objects.create(name="Chitral only")
    organisation.valleys.set([chitral])
    staff_user.organisation = organisation
    staff_user.save()
    return staff_user


# ---------- LM-04: the lakes for the map and the list ----------


def test_a_lake_has_what_the_map_and_the_list_show(client_for, officer, ghizer):
    first = client_for(officer).get(LAKES_URL, {"valley": ghizer.pk}).json()["results"][0]

    assert first["code"] == "L-001"
    assert first["area_ha"] == pytest.approx(18.4)
    assert first["level"] == "watch"
    assert first["last_pass_at"].startswith("2026-12-12T05:40")  # 10:40 in Pakistan
    assert (first["lat"], first["lng"]) == pytest.approx((36.735, 73.582))
    assert first["district"] == "Gupis-Yasin and Ghizer"
    assert first["lakes_in_valley"] == 3


def test_all_districts_together(client_for, officer):
    body = client_for(officer).get(LAKES_URL, {"valley": "all"}).json()

    assert {row["valley"] for row in body["results"]} == {"Ghizer", "Chitral"}
    assert len(body["results"]) == 5


def test_all_districts_means_all_the_user_may_see(client_for, chitral_staff):
    rows = client_for(chitral_staff).get(LAKES_URL, {"valley": "all"}).json()["results"]

    assert [row["code"] for row in rows] == ["L-004", "L-005"]


def test_lakes_need_a_dashboard_account(api_client, client_for, community_user):
    assert api_client.get(LAKES_URL, {"valley": "all"}).status_code in (401, 403)
    assert client_for(community_user).get(LAKES_URL, {"valley": "all"}).status_code == 403


def test_a_lake_hidden_by_cloud_says_so(client_for, officer, ghizer):
    rows = client_for(officer).get(LAKES_URL, {"valley": ghizer.pk}).json()["results"]

    under_cloud = {row["code"]: row["is_under_cloud"] for row in rows}
    assert under_cloud == {"L-001": False, "L-002": False, "L-003": True}


def test_growth_in_30_days(ghizer):
    rows = {row["code"]: row for row in lake_rows(valley=ghizer)}

    assert rows["L-001"]["growth_30_days_percent"] == pytest.approx(10.8)  # 16.6 ha on 12 November


def test_no_growth_figure_without_an_older_result(badswat):
    badswat.measurements.exclude(pk=badswat.measurements.first().pk).delete()

    assert lake_rows(code="L-001")[0]["growth_30_days_percent"] is None


def test_a_lake_without_any_result_is_not_listed(badswat):
    badswat.measurements.all().delete()

    assert lake_rows(code="L-001") == []


# ---------- LM-05: one lake ----------


def test_area_history_with_the_past_maximum(client_for, officer):
    lake = client_for(officer).get(lake_url("L-001")).json()

    assert lake["past_max_ha"] == pytest.approx(16.7)
    assert len(lake["history"]) == 13
    times = [point["acquired_at"] for point in lake["history"]]
    assert times == sorted(times)
    assert lake["history"][-1]["area_ha"] == pytest.approx(18.4)


def test_history_names_the_sensor_of_each_result(client_for, officer):
    history = client_for(officer).get(lake_url("L-001")).json()["history"]

    july = next(point for point in history if point["acquired_at"].startswith("2026-07"))
    assert july["sensor_name"] == "Sentinel-1"  # the July optical image was under cloud


def test_latest_images_with_outlines_to_compare(client_for, officer):
    images = client_for(officer).get(lake_url("L-001")).json()["images"]

    assert len(images) == 6
    assert images[0]["acquired_at"].startswith("2026-12-12")
    assert images[1]["acquired_at"].startswith("2026-12-07")
    assert images[0]["outline"]["type"] == "MultiPolygon"
    assert images[0]["outline"] != images[1]["outline"]


def test_notes_on_glacier_slope_and_dam(client_for, officer):
    notes = client_for(officer).get(lake_url("L-001")).json()["notes"]

    assert [(note["subject"], note["state_name"]) for note in notes] == [
        ("glacier", "Normal"),
        ("slope", "Moving"),
        ("dam", "Stable"),
    ]
    assert notes[1]["text"] == "Slow movement detected"


def test_lake_facts_of_the_design(client_for, officer):
    lake = client_for(officer).get(lake_url("L-001")).json()

    assert lake["elevation_m"] == 4210
    assert lake["first_village"] == "Badswat"
    assert lake["village_distance_km"] == pytest.approx(4.2)
    assert lake["is_sample"] is True


def test_a_lake_outside_the_organisation_is_not_found(client_for, chitral_staff):
    client = client_for(chitral_staff)

    assert client.get(lake_url("L-001")).status_code == 404
    assert client.get(lake_url("L-004")).status_code == 200


def test_names_shown_in_the_admin_pages(badswat):
    result = badswat.measurements.first()

    assert str(badswat) == "L-001 Badswat upper lake"
    assert str(result) == "L-001 18.4 ha"
    assert str(result.image) == "SAMPLE_S2_GHIZER_20261212"
    assert str(badswat.notes.first()) == "L-001 glacier: normal"
    assert Lake.objects.count() == 5
