"""CA-02 (FC-83): the alert level of my village on the home screen.

Acceptance criteria:
- The level is shown with colour, icon and label.
- The time of the last update and a short "what to do" line are shown.
"""

from datetime import datetime, timedelta

import pytest
from django.utils import timezone

from apps.community.alerts import LEVEL_NAMES, WHAT_TO_DO
from apps.lakes.models import Lake
from apps.monitoring import sample_data
from apps.places.models import Valley

pytestmark = pytest.mark.django_db


def test_a_village_with_an_alert(get, badswat):
    status = get(badswat, "status").json()

    assert status["village"]["name"] == "Badswat"
    assert (status["level"], status["level_name"]) == ("watch", "Watch")
    assert status["message"].startswith("Be ready to move.")
    assert status["what_to_do"].startswith("Get ready to leave.")
    assert (status["alert"], status["sent_at"][:10]) == ("A-0012", "2026-12-12")
    assert status["is_sample"] is True


def test_the_time_of_the_last_update_is_shown(get, badswat):
    updated = datetime.fromisoformat(get(badswat, "status").json()["updated_at"])

    assert timezone.now() - updated < timedelta(minutes=1)


def test_a_village_without_an_alert(get, gupis):
    status = get(gupis, "status").json()

    assert (status["level"], status["level_name"]) == ("none", "No alert")
    assert status["message"] == "There is no alert for your village."
    assert (status["alert"], status["sent_at"]) == (None, None)


def test_the_level_differs_from_village_to_village(get, village):
    assert get(village("Golen"), "status").json()["level"] == "warning"
    assert get(village("Ishkoman"), "status").json()["level"] == "watch"


def test_the_highest_active_alert_is_shown(get, badswat, monkeypatch):
    """A newer Advisory for another lake must not hide the Warning."""
    first = next(alert for alert in sample_data.ALERTS if alert["code"] == "A-0012")
    newer = {
        **first,
        "code": "A-0099",
        "level": "advisory",
        "sent_at": first["sent_at"] + timedelta(days=1),
    }
    rows = [{**first, "level": "warning"}, newer]
    monkeypatch.setattr(sample_data, "ALERTS", rows)

    status = get(badswat, "status").json()

    assert (status["level"], status["alert"]) == ("warning", "A-0012")


def test_only_a_sent_alert_changes_the_level(get, gupis):
    """Every lake of the valley goes to Watch, but no officer has sent an alert to Gupis."""
    Lake.objects.filter(valley=gupis.valley).update(level="watch")

    assert get(gupis, "status").json()["level"] == "none"


def test_every_level_has_a_label_and_a_line():
    assert LEVEL_NAMES.keys() == WHAT_TO_DO.keys()


def test_no_sign_in_is_needed_and_an_old_token_does_no_harm(api_client, badswat):
    path = f"/api/community/villages/{badswat.pk}/status/"

    assert api_client.get(path, headers={"Authorization": "Token ended"}).status_code == 200


def test_a_village_that_is_not_covered_is_not_found(get, badswat, api_client):
    assert api_client.get("/api/community/villages/99999/status/").status_code == 404

    Valley.objects.filter(name="Ghizer").update(is_pilot=False)

    assert get(badswat, "status").status_code == 404
