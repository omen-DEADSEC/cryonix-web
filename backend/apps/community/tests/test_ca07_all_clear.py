"""CA-07 (FC-88): the All clear message.

Acceptance criteria:
- The All clear replaces the alert on the home screen.
- It is kept in the alert history.
"""

from datetime import datetime, timedelta

import pytest
from django.core.management import call_command
from django.utils import timezone

from apps.community import push
from apps.community.models import PushDevice
from apps.community.push import Result, Sender
from apps.monitoring import sample_data

pytestmark = pytest.mark.django_db


class FakeSender(Sender):
    def __init__(self):
        self.sent = []

    def send(self, token, data):
        self.sent.append(data)
        return Result.SENT


def close(monkeypatch, code, ago=timedelta(0)):
    """The officer closes an alert."""
    closed = {
        "status": "closed",
        "closed_at": timezone.now() - ago,
        "all_clear_message": "It is safe again.",
    }
    rows = [{**row, **closed} if row["code"] == code else row for row in sample_data.ALERTS]
    monkeypatch.setattr(sample_data, "ALERTS", rows)


def test_the_all_clear_replaces_the_alert(get, badswat, monkeypatch):
    assert get(badswat, "status").json()["level"] == "watch"

    close(monkeypatch, "A-0012")

    status = get(badswat, "status").json()
    assert (status["level"], status["level_name"]) == ("all_clear", "All clear")
    assert (status["message"], status["alert"]) == ("It is safe again.", "A-0012")
    assert status["what_to_do"] == "Return only when local officials say so."


def test_the_time_is_that_of_the_all_clear(get, badswat, monkeypatch):
    close(monkeypatch, "A-0012", ago=timedelta(hours=5))

    sent_at = datetime.fromisoformat(get(badswat, "status").json()["sent_at"])

    assert timezone.now() - sent_at == pytest.approx(timedelta(hours=5), abs=timedelta(minutes=1))


@pytest.mark.parametrize(("hours", "level"), [(71, "all_clear"), (73, "none")])
def test_the_all_clear_ends_after_three_days(get, badswat, monkeypatch, hours, level):
    close(monkeypatch, "A-0012", ago=timedelta(hours=hours))

    assert get(badswat, "status").json()["level"] == level
    assert get(badswat, "alerts").json()["results"][0]["level"] == "all_clear"  # still there


def test_an_alert_that_is_still_active_is_never_hidden(get, village):
    """An older alert of Immit is closed, the newer one is not."""
    assert get(village("Immit"), "status").json()["level"] == "watch"


def test_it_is_kept_in_the_history(get, village):
    rows = get(village("Tildas"), "alerts").json()["results"]

    assert [(row["alert"], row["level"]) for row in rows] == [
        ("A-0008", "all_clear"),
        ("A-0008", "watch"),
    ]


def test_it_is_pushed_to_the_phones(village, monkeypatch, capsys):
    sender = FakeSender()
    monkeypatch.setattr(push, "get_sender", lambda: sender)
    PushDevice.objects.create(token="t1", village=village("Tildas"))

    call_command("send_test_push", "A-0008")

    (data,) = sender.sent
    assert (data["type"], data["level_name"]) == ("all_clear", "All clear")
    assert data["message"].startswith("The danger has passed.")
    assert data["is_test"] == "true"
    assert all(isinstance(value, str) for value in data.values())
    assert "Tildas: 1 sent" in capsys.readouterr().out
