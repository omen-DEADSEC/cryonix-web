"""CA-01 (FC-82): choose my village on first open.

Acceptance criteria:
- The village is picked from a list or by location.
- The village can be changed later in the settings.
"""

import pytest

from apps.places.models import Valley, Village

pytestmark = pytest.mark.django_db

VILLAGES = "/api/public/villages/"
ME = "/api/auth/me/"


def test_the_list_has_every_village_of_the_active_valleys(api_client):
    rows = api_client.get(VILLAGES).json()

    assert len(rows) == Village.objects.filter(valley__is_pilot=True).count() == 8
    row = next(row for row in rows if row["name"] == "Badswat")
    assert (row["valley"], row["district"]) == ("Ghizer", "Gupis-Yasin and Ghizer")


def test_every_village_has_a_position_for_the_choice_by_location(api_client):
    for row in api_client.get(VILLAGES).json():
        assert 35.5 < row["lat"] < 37.5, row["name"]
        assert 71.5 < row["lng"] < 74.5, row["name"]


def test_a_village_without_a_position_can_still_be_chosen(api_client, gupis):
    Village.objects.filter(pk=gupis.pk).update(location=None)

    row = next(row for row in api_client.get(VILLAGES).json() if row["name"] == "Gupis")

    assert (row["lat"], row["lng"]) == (None, None)


def test_a_community_member_changes_the_village(client_for, community_user, badswat):
    answer = client_for(community_user).patch(ME, {"village": badswat.pk}, format="json")

    assert answer.status_code == 200
    assert answer.json()["village_id"] == badswat.pk
    community_user.refresh_from_db()
    assert community_user.village == badswat


def test_a_village_of_a_valley_that_is_not_active_is_refused(client_for, community_user, village):
    Valley.objects.filter(name="Chitral").update(is_pilot=False)

    answer = client_for(community_user).patch(ME, {"village": village("Golen").pk}, format="json")

    assert answer.status_code == 400


def test_staff_have_no_village(client_for, officer, badswat):
    answer = client_for(officer).patch(ME, {"village": badswat.pk}, format="json")

    assert answer.status_code == 400
    assert answer.json()["village"] == ["Only community members have a village."]
