"""Tools shared by the apps: emails that never stop a request, safe CSV cells, request limits."""

import pytest
from django.core.cache import cache
from django.urls import reverse
from redis.exceptions import RedisError

from apps.core import mail
from apps.core.spreadsheets import safe_cell

SIGN_IN = reverse("auth:sign-in")
WRONG = {"email": "nobody@akah.org", "password": "wrong"}


# ---------- email ----------


def test_email_is_sent(mailoutbox):
    assert mail.deliver("Subject", "Text", ["a@akah.org"]) is True
    assert mailoutbox[0].to == ["a@akah.org"]


def test_mail_server_problem_is_logged_not_raised(monkeypatch, caplog):
    def refuse(**kwargs):
        raise ConnectionRefusedError

    monkeypatch.setattr(mail, "send_mail", refuse)

    assert mail.deliver("Subject", "Text", ["a@akah.org"]) is False
    assert "could not be sent" in caplog.text


# ---------- CSV cells ----------


@pytest.mark.parametrize("text", ['=HYPERLINK("http://x")', "+1+cmd", "-2+3", "@SUM(A1)", "\tx"])
def test_text_that_looks_like_a_formula_is_made_safe(text):
    assert safe_cell(text) == f"'{text}"


@pytest.mark.parametrize("value", ["-8.7", "+10.2", "12%", 4.2, "Badswat upper lake", ""])
def test_numbers_and_normal_text_stay_as_they_are(value):
    assert safe_cell(value) == str(value)


# ---------- request limits ----------


@pytest.mark.django_db
def test_a_made_up_address_does_not_avoid_the_limit(api_client):
    """The Gateway adds the real sender at the end of X-Forwarded-For."""
    codes = [
        api_client.post(
            SIGN_IN, WRONG, HTTP_X_FORWARDED_FOR=f"10.0.0.{number}, 203.0.113.9"
        ).status_code
        for number in range(31)
    ]

    assert codes[:30] == [400] * 30
    assert codes[30] == 429


@pytest.mark.django_db
def test_sign_in_works_when_the_shared_cache_is_down(api_client, monkeypatch):
    def down(*args, **kwargs):
        raise RedisError("no connection")

    monkeypatch.setattr(type(cache._connections["default"]), "get", down)

    assert api_client.post(SIGN_IN, WRONG).status_code == 400
