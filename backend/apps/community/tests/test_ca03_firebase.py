"""CA-03 (FC-84): what is sent to Firebase and how its answers are read. No test goes to the
internet and no real key is used."""

import json
from types import SimpleNamespace

import pytest
from django.core.exceptions import ImproperlyConfigured
from google.auth.exceptions import RefreshError
from requests import ConnectionError as NoConnection

from apps.community import firebase
from apps.community.push import Result, SwitchedOffSender, get_sender


class FakeSession:
    """One Firebase answer for every message."""

    def __init__(self, status=200, body=None, error=None):
        self.status, self.body, self.error = status, body, error
        self.requests = []

    def post(self, url, json, timeout):
        self.requests.append((url, json))
        if self.error:
            raise self.error
        return SimpleNamespace(ok=self.status < 400, status_code=self.status, json=self._json)

    def _json(self):
        if self.body is None:
            raise ValueError("no JSON")
        return self.body


@pytest.fixture
def sender_with(monkeypatch):
    """A FirebaseSender whose session gives the wanted answer."""
    monkeypatch.setattr(
        firebase.Credentials, "from_service_account_info", lambda info, scopes: object()
    )

    def _make(**answer):
        session = FakeSession(**answer)
        monkeypatch.setattr(firebase, "AuthorizedSession", lambda credentials: session)
        return firebase.FirebaseSender(json.dumps({"project_id": "cryonix-test"})), session

    return _make


def refusal(code):
    return {"error": {"status": "X", "details": [{"@type": "other"}, {"errorCode": code}]}}


def test_the_message_is_urgent_and_has_data_only(sender_with):
    sender, session = sender_with()

    assert sender.send("phone", {"level": "watch"}) == Result.SENT

    url, body = session.requests[0]
    assert url == "https://fcm.googleapis.com/v1/projects/cryonix-test/messages:send"
    message = body["message"]
    assert (message["token"], message["data"]) == ("phone", {"level": "watch"})
    assert message["android"] == {"priority": "HIGH", "ttl": "43200s"}
    assert "notification" not in message


@pytest.mark.parametrize(
    ("answer", "result"),
    [
        ({"status": 404, "body": refusal("UNREGISTERED")}, Result.GONE),
        ({"status": 404, "body": {"error": {"status": "NOT_FOUND"}}}, Result.FAILED),
        ({"status": 400, "body": refusal("INVALID_ARGUMENT")}, Result.FAILED),
        ({"status": 503}, Result.FAILED),
        ({"error": NoConnection()}, Result.FAILED),
        ({"error": RefreshError("bad key")}, Result.FAILED),
    ],
)
def test_the_answers_of_firebase(sender_with, answer, result):
    sender, _session = sender_with(**answer)

    assert sender.send("phone", {}) == result


def test_the_token_is_never_written_to_the_log(sender_with, caplog):
    sender, _session = sender_with(status=400, body=refusal("INVALID_ARGUMENT"))

    sender.send("secret-phone-token", {})

    assert "INVALID_ARGUMENT" in caplog.text
    assert "secret-phone-token" not in caplog.text


@pytest.mark.parametrize("key", ["not json", "{}", '{"project_id": "x"}'])
def test_a_wrong_key_file_is_reported_without_its_text(settings, key):
    settings.FIREBASE_CREDENTIALS = key

    with pytest.raises(ImproperlyConfigured, match="not a valid key file") as error:
        get_sender()

    assert key not in str(error.value)


def test_the_key_switches_push_on(settings, sender_with):
    assert isinstance(get_sender(), SwitchedOffSender)

    sender_with()
    settings.FIREBASE_CREDENTIALS = '{"project_id": "cryonix-test"}'

    assert isinstance(get_sender(), firebase.FirebaseSender)
