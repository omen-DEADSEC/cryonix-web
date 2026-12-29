"""DR-01 (FC-92): an overview with a map and key numbers.

Acceptance criteria:
- The overview shows lakes by level, active alerts, people at risk, shelters and node health.
- Each number opens its detail page (lakes, alerts, exposure, shelters, network).

Sprint 1 reads the sample data in apps/monitoring/sample_data.py.
"""

from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.lakes.flags import flag_lakes
from apps.lakes.models import Lake
from apps.lakes.tests.factories import at, measure
from apps.monitoring import services
from apps.organisations.models import Organisation

pytestmark = pytest.mark.django_db

OVERVIEW_URL = reverse("monitoring:overview")


def overview_of(client, valley):
    response = client.get(OVERVIEW_URL, {"valley": valley.pk})
    assert response.status_code == 200
    return response.json()["results"]


# ---------- the key numbers ----------


def test_lakes_by_level(client_for, officer, ghizer):
    lakes = overview_of(client_for(officer), ghizer)["lakes"]

    assert lakes == {"total": 3, "baseline": 1, "advisory": 1, "watch": 1, "warning": 0}


def test_active_alerts(client_for, officer, ghizer, chitral):
    client = client_for(officer)

    assert overview_of(client, ghizer)["active_alerts"] == 1  # A-0012; A-0009 is closed
    assert overview_of(client, chitral)["active_alerts"] == 1


def test_people_at_risk_from_the_largest_scenario_of_raised_lakes(client_for, officer, ghizer):
    # L-001 (Watch): 1180 in the 100% scenario; L-002 (Advisory): 310; L-003 is Baseline
    assert overview_of(client_for(officer), ghizer)["people_at_risk"] == 1490


def test_shelters_open_and_free_places(client_for, officer, ghizer):
    shelters = overview_of(client_for(officer), ghizer)["shelters"]

    # Tildas ridge is full; Immit is filling but still open
    assert shelters == {"total": 6, "open": 5, "free": 336 + 10 + 900 + 250 + 800}


def test_node_health(client_for, officer, ghizer):
    nodes = overview_of(client_for(officer), ghizer)["nodes"]

    assert nodes == {"total": 3, "online": 2, "silent": ["R-03"]}


def test_needs_attention_lists_raised_lakes_highest_first(client_for, officer, ghizer):
    rows = overview_of(client_for(officer), ghizer)["needs_attention"]

    assert [(row["code"], row["level"]) for row in rows] == [
        ("L-001", "watch"),
        ("L-002", "advisory"),
    ]
    assert rows[0]["reason"] == "Area +10.2% against its past maximum"


def test_needs_attention_lists_lakes_that_wait_for_review(client_for, officer, ghizer):
    tildas = Lake.objects.get(code="L-003")
    measure(tildas, at(12, 20), 4.9)
    flag_lakes()

    rows = overview_of(client_for(officer), ghizer)["needs_attention"]

    assert [(row["code"], row["level"], row["waits_for_review"]) for row in rows] == [
        ("L-001", "watch", None),
        ("L-002", "advisory", None),
        ("L-003", "baseline", "Area above past maximum"),
    ]


def test_a_valley_that_is_switched_off_is_not_shown(client_for, officer, ghizer, chitral):
    ghizer.is_pilot = False
    ghizer.save()
    client = client_for(officer)

    assert client.get(OVERVIEW_URL, {"valley": ghizer.pk}).status_code == 400
    assert client.get("/api/monitoring/lakes/L-001/").status_code == 404
    rows = client.get("/api/monitoring/lakes/?valley=all").json()["results"]
    assert {row["valley"] for row in rows} == {"Chitral"}


def test_the_assembly_points_agree_with_shelters_and_plans(ghizer):
    points = {point["name"]: point for point in services.assembly_points("Ghizer")}

    for shelter in services.shelter_rows("Ghizer"):
        assert points[shelter["name"]]["capacity"] == shelter["capacity"]
    assert points["Badswat school ground"]["households_served"] > 0


def test_last_alert_delivery_per_channel(client_for, officer, ghizer):
    delivery = overview_of(client_for(officer), ghizer)["last_delivery"]

    assert delivery["code"] == "A-0012"
    assert delivery["villages"] == 3
    assert {row["key"]: row["percent"] for row in delivery["channels"]} == {
        "lora": 99,
        "app": 64,
        "cell": 91,
    }


def test_map_points(client_for, officer, ghizer):
    points = overview_of(client_for(officer), ghizer)["map"]

    assert {lake["code"] for lake in points["lakes"]} == {"L-001", "L-002", "L-003"}
    assert len(points["shelters"]) == 6
    assert {"lat", "lng", "online"} <= set(points["nodes"][0])


def test_overview_is_marked_as_sample(client_for, officer, ghizer):
    response = client_for(officer).get(OVERVIEW_URL, {"valley": ghizer.pk})

    assert response.json()["is_sample"] is True


# ---------- each number opens its detail page ----------

DETAIL_PAGES = [
    ("monitoring:lakes", 3),
    ("monitoring:alerts", 3),
    ("monitoring:exposure", 3),
    ("monitoring:shelters", 6),
    ("monitoring:nodes", 3),
]


@pytest.mark.parametrize(("url_name", "count"), DETAIL_PAGES)
def test_detail_pages_list_the_valley(client_for, officer, ghizer, url_name, count):
    response = client_for(officer).get(reverse(url_name), {"valley": ghizer.pk})

    assert response.status_code == 200
    assert response.json()["valley"] == "Ghizer"
    assert len(response.json()["results"]) == count


def test_lakes_are_listed_by_hazard_rank(client_for, officer, ghizer):
    rows = client_for(officer).get(reverse("monitoring:lakes"), {"valley": ghizer.pk}).json()

    assert [row["code"] for row in rows["results"]] == ["L-001", "L-002", "L-003"]


def test_alerts_newest_first_with_delivery(client_for, officer, ghizer):
    rows = client_for(officer).get(reverse("monitoring:alerts"), {"valley": ghizer.pk}).json()

    assert [row["code"] for row in rows["results"]] == ["A-0012", "A-0009", "A-0008"]
    assert rows["results"][0]["delivered_percent"] == 85


def test_shelter_status_follows_the_filling_threshold(client_for, officer, ghizer):
    rows = client_for(officer).get(reverse("monitoring:shelters"), {"valley": ghizer.pk}).json()

    status = {row["name"]: row["status"] for row in rows["results"]}
    assert status["Immit jamatkhana hill"] == "filling"  # 140 of 150 is above 90%
    assert status["Tildas ridge"] == "full"
    assert status["Ishkoman polo ground"] == "open"


def test_nodes_show_silent_state(client_for, officer, ghizer):
    rows = client_for(officer).get(reverse("monitoring:nodes"), {"valley": ghizer.pk}).json()

    silent = {row["code"]: row["is_silent"] for row in rows["results"]}
    assert silent == {"G-01": False, "R-03": True, "V-07": False}


# ---------- who sees what ----------


def test_valley_is_required(client_for, officer):
    response = client_for(officer).get(OVERVIEW_URL)

    assert response.status_code == 400
    assert "valley" in response.json()


def test_staff_see_only_their_organisation_valleys(client_for, make_user, ghizer, chitral):
    gbdma = Organisation.objects.get(name="GB-DMA")  # Ghizer only
    field = make_user(email="field@gbdma.gov.pk", role="staff", organisation=gbdma)
    client = client_for(field)

    assert client.get(OVERVIEW_URL, {"valley": ghizer.pk}).status_code == 200
    other = client.get(OVERVIEW_URL, {"valley": chitral.pk})
    assert other.status_code == 400
    assert "does not cover this valley" in other.json()["valley"][0]


def test_staff_may_see_network_health(client_for, staff_user, ghizer):
    # Figma W22: organisation staff may view delivery and network health
    assert (
        client_for(staff_user).get(reverse("monitoring:nodes"), {"valley": ghizer.pk}).status_code
        == 200
    )


def test_community_members_have_no_dashboard(client_for, community_user, ghizer):
    response = client_for(community_user).get(OVERVIEW_URL, {"valley": ghizer.pk})

    assert response.status_code == 403


def test_signed_out_users_are_refused(api_client, ghizer):
    assert api_client.get(OVERVIEW_URL, {"valley": ghizer.pk}).status_code == 401


# ---------- node times are relative to now ----------


def test_node_report_time_is_worked_out_from_now():
    node = services.get_node("R-03")

    assert timezone.now() - node["last_report"] - timedelta(minutes=70) < timedelta(seconds=5)
