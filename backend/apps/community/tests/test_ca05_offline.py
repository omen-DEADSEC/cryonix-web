"""CA-05 (FC-86): map, route and shelter work without internet. The backend part: one answer
with everything, and a cheap way to ask whether it changed.

Acceptance criteria:
- The data of the village is stored on the phone after the first sync.
- An offline label is shown when there is no network (in the app).
- The data is refreshed when the network returns.
"""

from datetime import timedelta

import pytest
from django.utils import timezone

from apps.monitoring import sample_data
from apps.places.models import Village

pytestmark = pytest.mark.django_db


def test_one_answer_has_everything_for_the_phone(get, badswat):
    bundle = get(badswat).json()

    assert bundle["village"]["name"] == "Badswat"
    assert bundle["status"]["level"] == "watch"
    assert bundle["evacuation"]["safe_point"]["name"] == "Badswat school ground"
    assert bundle["evacuation"]["route"]["walking_minutes"] == 11
    assert bundle["flood_zone"]["type"] == "Polygon"


def test_the_map_area_holds_the_village_and_its_safe_point(get, badswat):
    bundle = get(badswat).json()

    area = bundle["map_area"]
    for place in (bundle["village"], bundle["evacuation"]["safe_point"]):
        assert area["west"] < place["lng"] < area["east"]
        assert area["south"] < place["lat"] < area["north"]


def test_a_village_without_a_plan_still_has_a_map(get, gupis, monkeypatch):
    monkeypatch.setattr("apps.community.evacuation.ROUTES", {})
    bundle = get(gupis).json()

    assert bundle["evacuation"]["route"] is None
    assert bundle["flood_zone"] is None
    assert bundle["map_area"]["west"] == pytest.approx(73.423)


def test_a_village_without_a_position(get, gupis, no_plan):
    no_plan("Gupis")
    Village.objects.filter(pk=gupis.pk).update(location=None)

    assert get(gupis).json()["map_area"] is None


def test_nothing_is_sent_again_when_nothing_changed(get, badswat, monkeypatch):
    etag = get(badswat)["ETag"]
    later = timezone.now() + timedelta(hours=5)
    monkeypatch.setattr("apps.community.alerts.timezone.now", lambda: later)

    answer = get(badswat, **{"If-None-Match": etag})

    assert answer.status_code == 304
    assert answer.content == b""


def test_a_new_alert_brings_the_data_again(get, badswat, monkeypatch):
    etag = get(badswat)["ETag"]
    changed = [{**alert, "level": "warning"} for alert in sample_data.ALERTS]
    monkeypatch.setattr(sample_data, "ALERTS", changed)

    answer = get(badswat, **{"If-None-Match": etag})

    assert answer.status_code == 200
    assert answer.json()["status"]["level"] == "warning"
    assert answer["ETag"] != etag


def test_every_village_has_its_own_data(get, badswat, gupis):
    assert get(badswat)["ETag"] != get(gupis)["ETag"]
