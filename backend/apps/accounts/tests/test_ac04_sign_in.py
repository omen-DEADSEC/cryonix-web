"""AC-04 (FC-17): staff sign in on the web and in the app with email and password.

Acceptance criteria:
- Correct details open the home screen of the user's role.
- Wrong details show one clear error, and five wrong tries lock the account for 15 minutes.
- Passwords are stored in hashed form.
"""

from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework.authtoken.models import Token

from apps.accounts.models import Role, User
from apps.accounts.tests.factories import STAFF_PASSWORD

pytestmark = pytest.mark.django_db

SIGN_IN_URL = reverse("auth:sign-in")
WRONG_MESSAGE = "Email or password is not correct."


def sign_in(api_client, email="officer@gbdma.gov.pk", password=STAFF_PASSWORD):
    return api_client.post(SIGN_IN_URL, {"email": email, "password": password}, format="json")


# ---------- correct details ----------


@pytest.mark.parametrize(
    ("role", "home_path"),
    [
        (Role.ADMIN, "/admin-home"),
        (Role.OFFICER, "/officer-home"),
        (Role.STAFF, "/staff-home"),
    ],
)
def test_correct_details_open_the_home_of_the_role(api_client, make_user, role, home_path):
    make_user(role=role)

    response = sign_in(api_client)

    assert response.status_code == 200
    body = response.json()
    assert body["user"]["role"] == role
    assert body["user"]["home_path"] == home_path
    assert body["token"]


def test_email_is_not_case_sensitive(api_client, officer):
    response = sign_in(api_client, email="Officer@GBDMA.gov.pk")

    assert response.status_code == 200


def test_token_opens_the_signed_in_user(api_client, officer):
    token = sign_in(api_client).json()["token"]
    api_client.credentials(HTTP_AUTHORIZATION=f"Token {token}")

    response = api_client.get(reverse("auth:me"))

    assert response.status_code == 200
    assert response.json()["email"] == "officer@gbdma.gov.pk"


def test_sign_out_ends_the_token(api_client, officer):
    token = sign_in(api_client).json()["token"]
    api_client.credentials(HTTP_AUTHORIZATION=f"Token {token}")

    assert api_client.post(reverse("auth:sign-out")).status_code == 204
    assert api_client.get(reverse("auth:me")).status_code == 401
    assert not Token.objects.exists()


def test_records_the_time_of_sign_in(api_client, officer):
    sign_in(api_client)

    officer.refresh_from_db()
    assert officer.last_login is not None


# ---------- wrong details: one clear error ----------


def test_wrong_password_shows_one_clear_error(api_client, officer):
    response = sign_in(api_client, password="not-the-password")

    assert response.status_code == 400
    assert response.json() == {"detail": WRONG_MESSAGE, "code": "wrong_credentials"}


def test_unknown_email_shows_the_same_error(api_client, officer):
    response = sign_in(api_client, email="nobody@gbdma.gov.pk")

    assert response.status_code == 400
    assert response.json()["detail"] == WRONG_MESSAGE


def test_switched_off_account_shows_the_same_error(api_client, make_user):
    make_user(is_active=False)

    response = sign_in(api_client)

    assert response.status_code == 400
    assert response.json()["detail"] == WRONG_MESSAGE


def test_missing_fields_are_reported(api_client):
    response = api_client.post(SIGN_IN_URL, {}, format="json")

    assert response.status_code == 400
    assert set(response.json()) == {"email", "password"}


# ---------- five wrong tries lock the account for 15 minutes ----------


def test_four_wrong_tries_do_not_lock(api_client, officer):
    for _ in range(4):
        sign_in(api_client, password="wrong")

    assert sign_in(api_client).status_code == 200


def test_fifth_wrong_try_locks_the_account(api_client, officer):
    for _ in range(4):
        sign_in(api_client, password="wrong")

    response = sign_in(api_client, password="wrong")

    assert response.status_code == 403
    assert response.json()["code"] == "locked"
    assert "15 more minutes" in response.json()["detail"]


def test_locked_account_refuses_even_the_right_password(api_client, officer):
    for _ in range(5):
        sign_in(api_client, password="wrong")

    response = sign_in(api_client)

    assert response.status_code == 403
    officer.refresh_from_db()
    assert officer.locked_until > timezone.now() + timedelta(minutes=14)


def test_lock_ends_after_15_minutes(api_client, officer):
    for _ in range(5):
        sign_in(api_client, password="wrong")
    User.objects.filter(pk=officer.pk).update(locked_until=timezone.now() - timedelta(seconds=1))

    assert sign_in(api_client).status_code == 200


def test_correct_sign_in_resets_the_count(api_client, officer):
    for _ in range(4):
        sign_in(api_client, password="wrong")
    sign_in(api_client)
    for _ in range(4):
        sign_in(api_client, password="wrong")

    assert sign_in(api_client).status_code == 200


# ---------- passwords are stored hashed ----------


def test_password_is_stored_hashed(officer):
    stored = User.objects.get(pk=officer.pk).password

    assert STAFF_PASSWORD not in stored
    assert stored.count("$") >= 2  # <algorithm>$...$<hash>
    assert officer.check_password(STAFF_PASSWORD)


def test_real_settings_use_a_strong_hasher():
    """The fast MD5 hasher is only for tests; the app itself keeps Django's PBKDF2 default."""
    from config.settings import base

    assert not hasattr(base, "PASSWORD_HASHERS")


def test_create_superuser_is_a_system_administrator(db):
    user = User.objects.create_superuser(email="Root@Cryonix.pk", password=STAFF_PASSWORD)

    assert user.role == Role.ADMIN
    assert user.email == "root@cryonix.pk"
    assert user.is_staff and user.is_superuser
