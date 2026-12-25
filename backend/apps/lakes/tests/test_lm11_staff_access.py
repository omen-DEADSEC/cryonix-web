"""LM-11 (FC-35): organisation staff see the lakes above their valleys.

Acceptance criteria:
- Only lakes above the staff member's valleys are shown.
- The staff member cannot review lakes or change levels.
"""

import pytest

from apps.lakes.flags import flag_lakes
from apps.lakes.models import Lake

from .factories import at, measure

pytestmark = pytest.mark.django_db

LAKES = "/api/monitoring/lakes/"
QUEUE = "/api/monitoring/reviews/"


@pytest.fixture
def ghizer_staff(staff_user, akah, ghizer):
    """The organisation of this staff member works only in Ghizer."""
    akah.valleys.set([ghizer])
    return staff_user


@pytest.fixture
def flag(tildas):
    measure(tildas, at(12, 20), 4.9)
    return flag_lakes()[0]


def test_only_the_lakes_of_their_valleys_are_listed(client_for, ghizer_staff):
    rows = client_for(ghizer_staff).get(LAKES, {"valley": "all"}).json()["results"]

    assert {row["code"] for row in rows} == {"L-001", "L-002", "L-003"}


def test_another_valley_is_refused(client_for, ghizer_staff, chitral):
    client = client_for(ghizer_staff)

    assert client.get(LAKES, {"valley": chitral.pk}).status_code == 400
    assert client.get(f"{LAKES}L-004/").status_code == 404
    assert client.get(f"{LAKES}L-001/").status_code == 200


@pytest.mark.parametrize("who", ["staff_user", "community_user"])
def test_staff_cannot_review_or_change_a_level(client_for, request, flag, who):
    client = client_for(request.getfixturevalue(who))

    assert client.get(QUEUE).status_code == 403
    answer = client.post(
        f"{QUEUE}{flag.pk}/", {"decision": "confirm", "note": "Please."}, format="json"
    )
    assert answer.status_code == 403
    assert Lake.objects.get(code="L-003").level == "baseline"


def test_a_lake_cannot_be_changed_through_its_page(client_for, staff_user, officer):
    for user in (staff_user, officer):
        response = client_for(user).patch(f"{LAKES}L-003/", {"level": "warning"}, format="json")
        assert response.status_code == 405


def test_staff_see_that_a_lake_waits_for_review(client_for, staff_user, flag):
    lake = client_for(staff_user).get(f"{LAKES}L-003/").json()

    assert lake["open_flag"]["reason_name"] == "Area above past maximum"


def test_without_sign_in_there_is_nothing(api_client):
    assert api_client.get(QUEUE).status_code in (401, 403)
