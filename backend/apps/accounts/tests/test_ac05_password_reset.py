"""AC-05 (FC-18): an authority officer can reset a forgotten password by email.

Acceptance criteria:
- A reset link is sent only to the registered email.
- The link works once and ends after 30 minutes.
"""

import re
from datetime import datetime, timedelta

import pytest
from django.urls import reverse

from apps.accounts.models import SignInToken
from apps.accounts.tests.factories import STAFF_PASSWORD, new_test_password

pytestmark = pytest.mark.django_db

REQUEST_URL = reverse("auth:password-reset")
CONFIRM_URL = reverse("auth:password-reset-confirm")
NEW_PASSWORD = new_test_password()
SAME_ANSWER = "If this email belongs to a Cryonix account"


def ask_for_link(api_client, email="officer@gbdma.gov.pk"):
    return api_client.post(REQUEST_URL, {"email": email}, format="json")


def link_parts(message):
    uid, token = re.search(r"/reset-password/([^/\s]+)/([^/\s]+)", message.body).groups()
    return uid, token


def set_password(api_client, uid, token, password=NEW_PASSWORD):
    body = {"uid": uid, "token": token, "new_password": password}
    return api_client.post(CONFIRM_URL, body, format="json")


# ---------- the link goes only to the registered email ----------


def test_sends_a_link_to_the_registered_email(api_client, officer, mailoutbox):
    response = ask_for_link(api_client, email="Officer@GBDMA.gov.pk")

    assert response.status_code == 200
    assert len(mailoutbox) == 1
    assert mailoutbox[0].to == ["officer@gbdma.gov.pk"]
    assert "https://frontend.test/reset-password/" in mailoutbox[0].body
    assert "30 minutes" in mailoutbox[0].body


def test_unknown_email_gets_no_mail_but_the_same_answer(api_client, officer, mailoutbox):
    response = ask_for_link(api_client, email="someone.else@gbdma.gov.pk")

    assert response.status_code == 200
    assert SAME_ANSWER in response.json()["detail"]
    assert mailoutbox == []


def test_switched_off_account_gets_no_mail(api_client, make_user, mailoutbox):
    make_user(is_active=False)

    ask_for_link(api_client)

    assert mailoutbox == []


def test_answer_does_not_reveal_whether_the_email_exists(api_client, officer):
    known = ask_for_link(api_client).json()
    unknown = ask_for_link(api_client, email="nobody@gbdma.gov.pk").json()

    assert known == unknown


# ---------- the link sets a new password ----------


def test_link_sets_a_new_password(api_client, officer, mailoutbox):
    ask_for_link(api_client)

    response = set_password(api_client, *link_parts(mailoutbox[0]))

    assert response.status_code == 200
    officer.refresh_from_db()
    assert officer.check_password(NEW_PASSWORD)
    assert not officer.check_password(STAFF_PASSWORD)


def test_new_password_must_be_strong(api_client, officer, mailoutbox):
    ask_for_link(api_client)

    response = set_password(api_client, *link_parts(mailoutbox[0]), password="12345678")

    assert response.status_code == 400
    assert "new_password" in response.json()


def test_reset_unlocks_the_account_and_signs_out_everywhere(api_client, officer, mailoutbox):
    SignInToken.objects.create(user=officer)
    for _ in range(5):
        api_client.post(
            reverse("auth:sign-in"),
            {"email": "officer@gbdma.gov.pk", "password": "wrong"},
            format="json",
        )
    ask_for_link(api_client)

    set_password(api_client, *link_parts(mailoutbox[0]))

    officer.refresh_from_db()
    assert officer.locked_until is None
    assert not SignInToken.objects.filter(user=officer).exists()
    sign_in = api_client.post(
        reverse("auth:sign-in"),
        {"email": "officer@gbdma.gov.pk", "password": NEW_PASSWORD},
        format="json",
    )
    assert sign_in.status_code == 200


# ---------- works once, ends after 30 minutes ----------


def test_link_works_only_once(api_client, officer, mailoutbox):
    ask_for_link(api_client)
    parts = link_parts(mailoutbox[0])
    set_password(api_client, *parts)

    response = set_password(api_client, *parts, password=new_test_password())

    assert response.status_code == 400
    assert "not valid any more" in response.json()["token"][0]


def test_link_ends_after_30_minutes(api_client, officer, mailoutbox, monkeypatch):
    ask_for_link(api_client)
    parts = link_parts(mailoutbox[0])
    later = datetime.now() + timedelta(minutes=31)
    monkeypatch.setattr(
        "django.contrib.auth.tokens.PasswordResetTokenGenerator._now", lambda self: later
    )

    response = set_password(api_client, *parts)

    assert response.status_code == 400
    officer.refresh_from_db()
    assert officer.check_password(STAFF_PASSWORD)


def test_link_still_works_at_29_minutes(api_client, officer, mailoutbox, monkeypatch):
    ask_for_link(api_client)
    parts = link_parts(mailoutbox[0])
    later = datetime.now() + timedelta(minutes=29)
    monkeypatch.setattr(
        "django.contrib.auth.tokens.PasswordResetTokenGenerator._now", lambda self: later
    )

    assert set_password(api_client, *parts).status_code == 200


def test_changed_link_is_refused(api_client, officer, mailoutbox):
    ask_for_link(api_client)
    uid, token = link_parts(mailoutbox[0])

    response = set_password(api_client, uid, token[:-2] + "xx")

    assert response.status_code == 400


def test_garbage_uid_is_refused(api_client, officer):
    response = set_password(api_client, "not-base64!", "token")

    assert response.status_code == 400
    assert "token" in response.json()
