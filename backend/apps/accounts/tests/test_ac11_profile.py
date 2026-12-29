"""AC-11 (FC-24): a staff member updates their profile and chooses their notifications.

Acceptance criteria:
- Name, phone and password can be changed.
- Notifications can be switched on or off for each type.
"""

import pytest
from django.urls import reverse

from apps.accounts.tests.factories import STAFF_PASSWORD, new_test_password
from apps.audit.models import AuditEntry
from apps.notifications import services as notifications
from apps.notifications.models import Notification

pytestmark = pytest.mark.django_db

ME_URL = reverse("auth:me")
PASSWORD_URL = reverse("auth:change-password")


# ---------- name and phone ----------


def test_change_name_and_phone(client_for, staff_user):
    response = client_for(staff_user).patch(
        ME_URL, {"full_name": "  Nadia   Shah ", "phone": "0300-1234567"}, format="json"
    )

    assert response.status_code == 200
    assert response.json()["full_name"] == "Nadia Shah"
    assert response.json()["phone"] == "+923001234567"
    entry = AuditEntry.objects.get(action="Changed own profile")
    assert entry.target == "name, phone"
    assert entry.actor == staff_user


def test_phone_can_be_removed(client_for, staff_user):
    client = client_for(staff_user)
    client.patch(ME_URL, {"phone": "03001234567"}, format="json")

    response = client.patch(ME_URL, {"phone": ""}, format="json")

    assert response.json()["phone"] is None


@pytest.mark.parametrize(
    ("values", "field"),
    [
        ({"full_name": " a "}, "full_name"),
        ({"phone": "12345"}, "phone"),
        ({"phone": "+441234567890"}, "phone"),
    ],
)
def test_bad_name_or_phone_is_refused(client_for, staff_user, values, field):
    response = client_for(staff_user).patch(ME_URL, values, format="json")

    assert response.status_code == 400
    assert field in response.json()


def test_phone_of_another_account_is_refused(client_for, staff_user, officer):
    officer.phone = "+923001234567"
    officer.save()

    response = client_for(staff_user).patch(ME_URL, {"phone": "03001234567"}, format="json")

    assert response.status_code == 400
    assert "already uses this number" in response.json()["phone"][0]


def test_preferences_alone_are_not_logged(client_for, staff_user):
    client_for(staff_user).patch(ME_URL, {"theme": "dark"}, format="json")

    assert not AuditEntry.objects.filter(action="Changed own profile").exists()


def test_role_and_email_cannot_be_changed_here(client_for, staff_user):
    client_for(staff_user).patch(
        ME_URL, {"role": "admin", "email": "boss@cryonix.pk"}, format="json"
    )

    staff_user.refresh_from_db()
    assert staff_user.role == "staff"
    assert staff_user.email == "staff@akah.org"


# ---------- password ----------


def test_change_password(api_client, client_for, staff_user):
    new_password = new_test_password()

    response = client_for(staff_user).post(
        PASSWORD_URL,
        {"current_password": STAFF_PASSWORD, "new_password": new_password},
        format="json",
    )

    assert response.status_code == 200
    staff_user.refresh_from_db()
    assert staff_user.check_password(new_password)
    assert AuditEntry.objects.filter(action="Changed own password").exists()
    signed_in = api_client.post(
        reverse("auth:sign-in"),
        {"email": "staff@akah.org", "password": new_password},
        format="json",
    )
    assert signed_in.status_code == 200


def test_wrong_current_password_is_refused(client_for, staff_user):
    response = client_for(staff_user).post(
        PASSWORD_URL,
        {"current_password": "not-it", "new_password": new_test_password()},
        format="json",
    )

    assert response.status_code == 400
    assert "current_password" in response.json()
    staff_user.refresh_from_db()
    assert staff_user.check_password(STAFF_PASSWORD)


def test_weak_new_password_is_refused(client_for, staff_user):
    response = client_for(staff_user).post(
        PASSWORD_URL, {"current_password": STAFF_PASSWORD, "new_password": "12345678"}
    )

    assert response.status_code == 400
    assert "new_password" in response.json()


def test_password_change_needs_sign_in(api_client):
    response = api_client.post(PASSWORD_URL, {"current_password": "x", "new_password": "y"})

    assert response.status_code == 401


# ---------- notifications on or off for each type ----------


def test_profile_lists_the_types_the_role_receives(client_for, staff_user, officer):
    assert client_for(staff_user).get(ME_URL).json()["notification_kinds"] == ["lake"]
    assert client_for(officer).get(ME_URL).json()["notification_kinds"] == ["lake", "node"]


def test_switched_off_type_is_not_received(client_for, officer, admin_user):
    client_for(officer).patch(ME_URL, {"lake_notifications": False}, format="json")

    notifications.lake_flagged("L-001", "watch")
    notifications.node_silent("R-03")

    officer_kinds = set(
        Notification.objects.filter(recipient=officer).values_list("kind", flat=True)
    )
    assert officer_kinds == {"node"}
    assert Notification.objects.filter(recipient=admin_user, kind="lake").exists()


def test_switching_a_type_back_on(client_for, officer):
    client = client_for(officer)
    client.patch(ME_URL, {"node_notifications": False}, format="json")
    client.patch(ME_URL, {"node_notifications": True}, format="json")

    notifications.node_silent("R-03")

    assert Notification.objects.filter(recipient=officer, kind="node").exists()


def test_wrong_current_passwords_lock_the_account(client_for, staff_user):
    client = client_for(staff_user)
    body = {"current_password": "not-it", "new_password": new_test_password()}
    for _ in range(4):
        assert "not right" in client.post(PASSWORD_URL, body).json()["current_password"][0]

    locked = client.post(PASSWORD_URL, body)
    right = client.post(PASSWORD_URL, {**body, "current_password": STAFF_PASSWORD})

    for answer in (locked, right):
        assert answer.status_code == 400
        assert "Try again in 15 minutes" in answer.json()["current_password"][0]
    staff_user.refresh_from_db()
    assert staff_user.is_locked and staff_user.check_password(STAFF_PASSWORD)
