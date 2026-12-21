"""AC-08 (FC-21): a system administrator adds organisations and links them to valleys.

Acceptance criteria:
- An organisation has a name, a type and one or more valleys.
- Staff of that organisation see the data of those valleys only.
"""

import pytest
from django.urls import reverse

from apps.audit.models import AuditEntry
from apps.notifications import services as notifications
from apps.notifications.models import Notification
from apps.organisations.models import Organisation

pytestmark = pytest.mark.django_db

LIST_URL = reverse("organisations:list")


@pytest.fixture
def ghizer_staff(make_user):
    gbdma = Organisation.objects.get(name="GB-DMA")
    return make_user(email="field@gbdma.gov.pk", role="staff", organisation=gbdma)


# ---------- name, type and valleys ----------


def test_pilot_organisations_are_there(client_for, admin_user):
    rows = {row["name"]: row for row in client_for(admin_user).get(LIST_URL).json()}

    assert set(rows) == {"AKAH", "GB-DMA", "PDMA Khyber Pakhtunkhwa", "Project team"}
    assert rows["GB-DMA"]["kind_label"] == "Authority"
    assert rows["GB-DMA"]["valley_names"] == ["Ghizer"]
    assert rows["AKAH"]["can_send_alerts"] is False


def test_add_an_organisation(client_for, admin_user, ghizer):
    response = client_for(admin_user).post(
        LIST_URL,
        {"name": "  UNDP   GLOF-II ", "kind": "partner", "valleys": [ghizer.pk]},
        format="json",
    )

    assert response.status_code == 201
    organisation = Organisation.objects.get(name="UNDP GLOF-II")
    assert organisation.kind == "partner"
    assert list(organisation.valleys.all()) == [ghizer]
    assert AuditEntry.objects.get(action="Added organisation").target == "UNDP GLOF-II · Ghizer"


@pytest.mark.parametrize(
    ("values", "field"),
    [
        ({"name": "New org", "kind": "partner", "valleys": []}, "valleys"),
        ({"name": "New org", "kind": "club", "valleys": [1]}, "kind"),
        ({"name": "", "kind": "partner", "valleys": [1]}, "name"),
        ({"name": "gb-dma", "kind": "partner", "valleys": [1]}, "name"),
    ],
)
def test_organisation_needs_name_type_and_valleys(client_for, admin_user, values, field):
    response = client_for(admin_user).post(LIST_URL, values, format="json")

    assert response.status_code == 400
    assert field in response.json()


def test_change_an_organisations_valleys(client_for, admin_user, ghizer, chitral):
    gbdma = Organisation.objects.get(name="GB-DMA")

    response = client_for(admin_user).patch(
        reverse("organisations:detail", args=[gbdma.pk]),
        {"valleys": [ghizer.pk, chitral.pk]},
        format="json",
    )

    assert response.status_code == 200
    assert set(gbdma.valleys.values_list("name", flat=True)) == {"Ghizer", "Chitral"}
    assert AuditEntry.objects.filter(action="Changed organisation").exists()


@pytest.mark.parametrize("who", ["officer", "staff_user"])
def test_only_administrators_manage_organisations(client_for, request, who, ghizer):
    client = client_for(request.getfixturevalue(who))

    assert client.get(LIST_URL).status_code == 403
    response = client.post(LIST_URL, {"name": "X", "kind": "partner", "valleys": [ghizer.pk]})
    assert response.status_code == 403


# ---------- staff see their valleys only ----------


def test_staff_see_only_their_valleys_in_the_picker(client_for, ghizer_staff):
    names = [row["name"] for row in client_for(ghizer_staff).get(reverse("valleys:list")).json()]

    assert names == ["Ghizer"]


def test_staff_without_organisation_see_no_valleys(client_for, make_user):
    loner = make_user(email="loner@akah.org", role="staff")

    assert client_for(loner).get(reverse("valleys:list")).json() == []


def test_officers_see_all_valleys(client_for, officer):
    names = {row["name"] for row in client_for(officer).get(reverse("valleys:list")).json()}

    assert names == {"Ghizer", "Chitral"}


def test_staff_cannot_report_on_other_valleys(client_for, ghizer_staff, ghizer, chitral):
    client = client_for(ghizer_staff)
    params = {"start": "2026-12-01", "end": "2026-12-16", "file_type": "csv"}
    url = reverse("reports:download", args=["lake-status"])

    own = client.get(url, {**params, "valley": ghizer.pk})
    other = client.get(url, {**params, "valley": chitral.pk})

    assert own.status_code == 200
    assert other.status_code == 400
    assert "does not cover this valley" in other.json()["valley"][0]


def test_staff_cannot_open_lakes_of_other_valleys(client_for, ghizer_staff):
    client = client_for(ghizer_staff)

    assert client.get(reverse("monitoring:lake", args=["L-001"])).status_code == 200  # Ghizer
    assert client.get(reverse("monitoring:lake", args=["L-004"])).status_code == 404  # Chitral


def test_staff_hear_only_about_lakes_in_their_valleys(ghizer_staff, staff_user, officer):
    notifications.lake_flagged("L-004", "warning")  # Chitral

    told = set(Notification.objects.values_list("recipient__email", flat=True))
    assert told == {"officer@gbdma.gov.pk", "staff@akah.org"}  # not field@gbdma.gov.pk
