"""LM-07 (FC-31): an officer confirms or rejects a flagged lake with a note.

Acceptance criteria:
- The review screen shows the image, the outline and the model confidence.
- Confirm raises the level; reject keeps it and saves the reason.
- The decision is saved with user and time.
"""

import pytest
from django.contrib.admin.sites import site
from django.utils import timezone

from apps.audit.models import AuditEntry
from apps.lakes.flags import flag_lakes
from apps.lakes.models import Lake, LakeFlag, WeatherCheck
from apps.lakes.reviews import ReviewError, decide

from .factories import at, measure

pytestmark = pytest.mark.django_db

QUEUE = "/api/monitoring/reviews/"


@pytest.fixture
def flag(tildas):
    """L-003 at Baseline has grown 6.5% above its past maximum."""
    measure(tildas, at(12, 20), 4.9, agreement_percent=61)
    return flag_lakes()[0]


def answer(client, flag, decision, note="Compared both images."):
    return client.post(f"{QUEUE}{flag.pk}/", {"decision": decision, "note": note}, format="json")


def level_of(code):
    return Lake.objects.get(code=code).level


# ---------- the review screen ----------


def test_the_review_shows_image_outline_and_confidence(client_for, officer, flag):
    (row,) = client_for(officer).get(QUEUE).json()["results"]

    assert row["image"]["sensor_name"] == "Sentinel-2"
    assert row["image"]["acquired_at"].startswith("2026-12-20")
    assert row["image"]["outline"]["type"] == "MultiPolygon"
    assert row["agreement_percent"] == 61
    assert row["needs_review"] is True


def test_the_most_dangerous_lake_comes_first(client_for, officer, flag, immit):
    measure(immit, at(12, 21), 8.5)
    flag_lakes()

    rows = client_for(officer).get(QUEUE).json()["results"]

    assert [row["lake"] for row in rows] == ["L-002", "L-003"]


# ---------- confirm and reject ----------


def test_confirm_raises_the_level(client_for, officer, flag):
    response = answer(client_for(officer), flag, "confirm")

    assert response.status_code == 200
    assert response.json() == {"lake": "L-003", "level": "advisory"}
    assert level_of("L-003") == "advisory"
    assert client_for(officer).get(QUEUE).json()["results"] == []


def test_reject_keeps_the_level_and_saves_the_reason(client_for, officer, flag):
    response = answer(client_for(officer), flag, "reject", "Snow at the shore.")

    assert response.status_code == 200
    assert level_of("L-003") == "baseline"
    flag.refresh_from_db()
    assert (flag.status, flag.note) == ("rejected", "Snow at the shore.")


def test_confirm_takes_a_lake_back_to_baseline(officer, immit):
    measure(immit, at(12, 20), 8.5)

    lake = decide(flag_lakes()[0].pk, officer, True, "Smaller again.")

    assert lake.level == "baseline"


def test_confirm_uses_the_forecast_that_is_already_there(officer, tildas):
    """10% growth and a heat wave in the forecast: Advisory by the officer, then Watch."""
    measure(tildas, at(12, 20), 5.2)
    flag = flag_lakes()[0]
    WeatherCheck.objects.create(
        lake=tildas, day=timezone.localdate(), checked_at=timezone.now(), is_dangerous=True
    )

    assert decide(flag.pk, officer, True, "Clear growth.").level == "watch"


@pytest.mark.parametrize("decision", ["confirm", "reject"])
@pytest.mark.parametrize("note", ["", "   "])
def test_both_answers_need_a_note(client_for, officer, flag, decision, note):
    response = answer(client_for(officer), flag, decision, note)

    assert response.status_code == 400
    assert response.json()["note"] == ["Write a short note with your reason."]
    assert level_of("L-003") == "baseline"


def test_another_word_than_confirm_or_reject_is_refused(client_for, officer, flag):
    assert answer(client_for(officer), flag, "warning").status_code == 400


# ---------- saved with user and time ----------


def test_the_decision_is_saved_with_user_and_time(client_for, officer, flag):
    before = timezone.now()
    answer(client_for(officer), flag, "confirm", "Compared both images.")

    flag.refresh_from_db()
    assert flag.decided_by == officer
    assert before <= flag.decided_at <= timezone.now()
    (review,) = client_for(officer).get("/api/monitoring/lakes/L-003/").json()["reviews"]
    assert review["decided_by"] == "Test Officer"
    assert review["note"] == "Compared both images."


@pytest.mark.parametrize(
    ("decision", "action", "target"),
    [
        ("confirm", "Confirmed flagged lake", "L-003 · Tildas glacier pond: Baseline → Advisory"),
        ("reject", "Rejected flagged lake", "L-003 · Tildas glacier pond: Baseline → Baseline"),
    ],
)
def test_the_decision_is_in_the_audit_log(client_for, officer, flag, decision, action, target):
    answer(client_for(officer), flag, decision, "My reason.")

    entry = AuditEntry.objects.filter(is_sample=False).get()
    assert entry.actor == officer
    assert (entry.category, entry.action, entry.target) == ("levels", action, target)
    assert entry.details["note"] == "My reason."


def test_a_closed_flag_cannot_be_reviewed_again(client_for, officer, flag):
    client = client_for(officer)
    answer(client, flag, "reject")

    response = answer(client, flag, "confirm")

    assert response.status_code == 409
    assert "already closed by Test Officer" in response.json()["detail"]
    assert level_of("L-003") == "baseline"


def test_a_withdrawn_flag_cannot_be_reviewed(officer, flag):
    LakeFlag.objects.filter(pk=flag.pk).update(status="withdrawn")

    with pytest.raises(ReviewError, match="No longer seen"):
        decide(flag.pk, officer, True, "Late answer.")


def test_the_admin_site_cannot_change_a_level():
    assert "level" in site._registry[Lake].readonly_fields
    assert not site._registry[LakeFlag].has_change_permission(None)
    assert not site._registry[LakeFlag].has_add_permission(None)
    assert not site._registry[LakeFlag].has_delete_permission(None)


def test_confirming_a_danger_never_lowers_the_level(officer, tildas):
    """The lake went to Warning while its flag waited."""
    measure(tildas, at(12, 20), 4.9)
    (flag,) = flag_lakes()
    Lake.objects.filter(pk=tildas.pk).update(level="warning")

    assert decide(flag.pk, officer, True, "Seen on both images.").level == "warning"


def test_no_news_of_a_level_that_did_not_change(officer, staff_user, badswat):
    """A confirmed loss of water at Watch: the news is the loss, not the level."""
    measure(badswat, at(12, 20), 2)
    (flag,) = flag_lakes()

    decide(flag.pk, officer, True, "Flood seen in the valley.")

    notice = staff_user.notifications.get()
    assert notice.title == "L-001 Badswat upper lake: Sudden loss of water"
    assert "The level stays at Watch" in notice.body
