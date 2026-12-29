"""CA-03 (FC-84): push notification and full-screen alert. The backend part: phones register, and
an alert reaches every phone of its villages with all that the alert screen shows.

Acceptance criteria:
- The alert screen shows the level, the safe point and a button for the route.
- Sound and vibration go on until the person taps the screen (in the app).
- The alert is delivered within the limits that the phone allows for urgent notifications.
"""

import pytest
from django.contrib.admin.sites import site
from django.core.management import CommandError, call_command

from apps.community import push
from apps.community.models import PushDevice
from apps.community.push import Result, alert_data, send_alert
from apps.monitoring.services import get_alert
from apps.places.models import Valley
from apps.system_settings.services import load_settings

from .conftest import TOKEN

pytestmark = pytest.mark.django_db

DEVICES = "/api/community/devices/"


class FakeSender:
    """Stands in for Firebase and remembers what was sent."""

    def __init__(self):
        self.sent = []
        self.results = {}

    def send(self, token, data):
        self.sent.append((token, data))
        return self.results.get(token, Result.SENT)


@pytest.fixture
def firebase(monkeypatch):
    sender = FakeSender()
    monkeypatch.setattr(push, "get_sender", lambda: sender)
    return sender


def add_phone(village, name):
    return PushDevice.objects.create(token=name, village=village)


# ---------- registering ----------


def test_a_phone_registers_for_its_village(api_client, badswat):
    answer = api_client.put(DEVICES, {"token": TOKEN, "village": badswat.pk}, format="json")

    assert answer.status_code == 201
    assert answer.json()["detail"] == "This phone receives the alerts of Badswat."
    device = PushDevice.objects.get()
    assert (device.token, device.village, device.platform) == (TOKEN, badswat, "android")
    assert TOKEN not in str(device)


def test_the_same_phone_moves_to_another_village(api_client, badswat, gupis):
    api_client.put(DEVICES, {"token": TOKEN, "village": badswat.pk}, format="json")

    answer = api_client.put(DEVICES, {"token": TOKEN, "village": gupis.pk}, format="json")

    assert answer.status_code == 200
    assert PushDevice.objects.get().village == gupis


@pytest.mark.parametrize("token", ["", "short", "has spaces " * 5, "a" * 513])
def test_a_wrong_token_is_refused(api_client, badswat, token):
    answer = api_client.put(DEVICES, {"token": token, "village": badswat.pk}, format="json")

    assert answer.status_code == 400
    assert not PushDevice.objects.exists()


def test_a_village_of_a_valley_that_is_not_active_is_refused(api_client, badswat):
    Valley.objects.filter(name="Ghizer").update(is_pilot=False)

    answer = api_client.put(DEVICES, {"token": TOKEN, "village": badswat.pk}, format="json")

    assert answer.status_code == 400


def test_a_phone_can_be_removed(api_client, badswat):
    add_phone(badswat, TOKEN)

    assert api_client.post(f"{DEVICES}remove/", {"token": TOKEN}).status_code == 204
    assert api_client.post(f"{DEVICES}remove/", {"token": TOKEN}).status_code == 204

    assert not PushDevice.objects.exists()


def test_the_admin_site_never_shows_a_token():
    admin = site._registry[PushDevice]

    assert "token" not in [*admin.list_display, *admin.fields]
    assert not admin.has_add_permission(None)
    assert not admin.has_change_permission(None)


# ---------- the message ----------


def test_the_message_has_all_that_the_alert_screen_shows(badswat):
    data = alert_data(get_alert("A-0012"), badswat)

    assert data["type"] == "alert"
    assert (data["level"], data["level_name"]) == ("watch", "Watch")
    assert data["safe_point"] == "Badswat school ground"
    assert int(data["walking_minutes"]) > 0
    assert data["advice"] == "Follow the marked path. Do not cross the river."
    assert data["is_test"] == "false"
    assert all(isinstance(value, str) for value in data.values())  # Firebase accepts only texts


def test_the_message_for_a_village_without_a_plan(gupis, no_plan):
    no_plan("Gupis")
    data = alert_data(get_alert("A-0012"), gupis)

    assert (data["safe_point"], data["walking_minutes"]) == ("", "")
    assert data["advice"].startswith("No approved route")


# ---------- sending ----------


def test_an_alert_goes_to_every_phone_of_its_villages_only(firebase, village, badswat, gupis):
    for name, place in (("b1", badswat), ("b2", badswat), ("i1", village("Immit")), ("g1", gupis)):
        add_phone(place, name)

    results = send_alert(get_alert("A-0012"))

    assert {token for token, _data in firebase.sent} == {"b1", "b2", "i1"}
    assert results == {"Badswat": {"sent": 2}, "Immit": {"sent": 1}, "Ishkoman": {}}
    assert dict(firebase.sent)["i1"]["village"] == "Immit"


def test_a_phone_without_the_app_is_removed(firebase, badswat):
    add_phone(badswat, "gone")
    add_phone(badswat, "bad line")
    firebase.results = {"gone": Result.GONE, "bad line": Result.FAILED}

    results = send_alert(get_alert("A-0012"))

    assert results["Badswat"] == {"removed": 1, "failed": 1}
    assert PushDevice.objects.get().token == "bad line"


def test_the_switch_on_the_settings_page_stops_push(firebase, badswat):
    add_phone(badswat, "b1")
    limits = load_settings()
    limits.app_enabled = False
    limits.save()

    assert send_alert(get_alert("A-0012")) == {}
    assert firebase.sent == []


# ---------- the command ----------


def test_without_a_key_push_is_switched_off(badswat, capsys):
    add_phone(badswat, "b1")

    call_command("send_test_push")

    out = capsys.readouterr().out
    assert "Badswat: 1 not sent (push is switched off)" in out
    assert "Immit: no phone registered" in out
    assert PushDevice.objects.exists()


def test_the_command_marks_the_alert_as_a_test(firebase, village):
    add_phone(village("Golen"), "g1")

    call_command("send_test_push", "A-0011")

    assert firebase.sent[0][1]["is_test"] == "true"


def test_the_command_with_the_channel_off_or_a_wrong_code(firebase, capsys):
    limits = load_settings()
    limits.app_enabled = False
    limits.save()
    call_command("send_test_push")
    assert "off in Settings" in capsys.readouterr().out

    with pytest.raises(CommandError, match="no alert A-9999"):
        call_command("send_test_push", "A-9999")
