"""AC-04 and AC-11: how long a sign-in lasts, and the lock on the Django admin page."""

from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import SignInToken
from apps.accounts.tests.factories import STAFF_PASSWORD, new_test_password
from apps.audit.models import AuditEntry
from apps.organisations.models import Organisation

pytestmark = pytest.mark.django_db

ME = reverse("auth:me")
ADMIN_LOGIN = reverse("admin:login")


def sign_in(client, user):
    answer = client.post(
        reverse("auth:sign-in"), {"email": user.email, "password": STAFF_PASSWORD}, format="json"
    )
    return answer.json()["token"]


def status_with(client, token):
    return client.get(ME, HTTP_AUTHORIZATION=f"Token {token}").status_code


def make_older(token, days):
    SignInToken.objects.filter(key=token).update(created=timezone.now() - timedelta(days=days))


# ---------- a sign-in ends ----------


def test_a_sign_in_ends_after_30_days(api_client, officer):
    token = sign_in(api_client, officer)
    make_older(token, 29)
    assert status_with(api_client, token) == 200

    make_older(token, 31)
    assert status_with(api_client, token) == 401


def test_every_device_has_its_own_sign_in(api_client, officer):
    office, home = sign_in(api_client, officer), sign_in(api_client, officer)
    assert office != home

    api_client.post(reverse("auth:sign-out"), HTTP_AUTHORIZATION=f"Token {office}")

    assert status_with(api_client, office) == 401
    assert status_with(api_client, home) == 200


def test_sign_ins_that_ended_are_cleared_away(api_client, officer):
    make_older(sign_in(api_client, officer), 31)

    sign_in(api_client, officer)

    assert officer.sign_ins.count() == 1


def test_an_ended_token_is_never_used_again(api_client, officer):
    old = sign_in(api_client, officer)
    make_older(old, 31)

    new = sign_in(api_client, officer)

    assert new != old
    assert status_with(api_client, old) == 401
    assert status_with(api_client, new) == 200


def test_password_change_signs_the_other_devices_out(api_client, officer):
    other = sign_in(api_client, officer)
    old = sign_in(api_client, officer)

    answer = api_client.post(
        reverse("auth:change-password"),
        {"current_password": STAFF_PASSWORD, "new_password": new_test_password()},
        format="json",
        HTTP_AUTHORIZATION=f"Token {old}",
    )

    assert status_with(api_client, old) == 401
    assert status_with(api_client, other) == 401
    assert status_with(api_client, answer.json()["token"]) == 200


def test_the_new_password_must_be_another_one(api_client, officer):
    token = sign_in(api_client, officer)

    answer = api_client.post(
        reverse("auth:change-password"),
        {"current_password": STAFF_PASSWORD, "new_password": STAFF_PASSWORD},
        format="json",
        HTTP_AUTHORIZATION=f"Token {token}",
    )

    assert answer.status_code == 400
    assert "different" in answer.json()["new_password"][0]


# ---------- the Django admin page ----------


@pytest.fixture
def superuser(admin_user):
    admin_user.is_staff = admin_user.is_superuser = True
    admin_user.save()
    return admin_user


def admin_login(client, user, password=STAFF_PASSWORD):
    return client.post(ADMIN_LOGIN, {"username": user.email, "password": password})


def test_admin_page_accepts_the_right_password(client, superuser):
    admin_login(client, superuser, "wrong")

    assert admin_login(client, superuser).status_code == 302
    superuser.refresh_from_db()
    assert superuser.failed_sign_in_count == 0


def test_admin_page_locks_after_five_wrong_passwords(client, superuser):
    for _ in range(5):
        admin_login(client, superuser, "wrong")

    superuser.refresh_from_db()
    assert superuser.is_locked
    assert admin_login(client, superuser).status_code == 200  # the login page again
    assert AuditEntry.objects.filter(action="Locked after wrong passwords").count() == 1


def test_admin_page_with_an_unknown_email(client, db):
    answer = client.post(ADMIN_LOGIN, {"username": "nobody@akah.org", "password": "x"})

    assert answer.status_code == 200


def test_changes_on_the_admin_page_are_in_the_audit_log(client, superuser, ghizer):
    client.force_login(superuser)
    form = {"name": "Test office", "kind": "partner", "valleys": [ghizer.pk]}

    client.post(reverse("admin:organisations_organisation_add"), form)
    office = Organisation.objects.get(name="Test office")
    client.post(
        reverse("admin:organisations_organisation_change", args=[office.pk]),
        {**form, "name": "New office"},
    )
    client.post(
        reverse("admin:organisations_organisation_delete", args=[office.pk]), {"post": "yes"}
    )

    entries = AuditEntry.objects.filter(actor=superuser).order_by("id")
    assert [(entry.action, entry.target) for entry in entries] == [
        ("Added in Django admin", "organisation: Test office"),
        ("Changed in Django admin", "organisation: New office"),
        ("Deleted in Django admin", "organisation: New office"),
    ]
