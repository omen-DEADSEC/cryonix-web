"""DR-06 (FC-97): an organisation staff member switches between light and dark themes.

Acceptance criteria (web part; the app part comes with the Android work):
- A toggle is offered on the web (top bar and Settings; tested in the browser).
- The choice is remembered for the next visit: in the browser, and on the account so it
  follows the user to any browser.
"""

import pytest
from django.urls import reverse

from apps.accounts.models import Theme
from apps.accounts.tests.factories import STAFF_PASSWORD

pytestmark = pytest.mark.django_db

ME_URL = reverse("auth:me")


def test_no_theme_until_the_user_picks_one(client_for, staff_user):
    assert client_for(staff_user).get(ME_URL).json()["theme"] == ""


def test_choice_is_saved_on_the_account(client_for, staff_user):
    response = client_for(staff_user).patch(ME_URL, {"theme": "dark"}, format="json")

    assert response.status_code == 200
    assert response.json()["theme"] == "dark"
    staff_user.refresh_from_db()
    assert staff_user.theme == Theme.DARK


def test_choice_is_remembered_at_the_next_sign_in(api_client, client_for, staff_user):
    client_for(staff_user).patch(ME_URL, {"theme": "dark"}, format="json")
    api_client.force_authenticate(None)

    response = api_client.post(
        reverse("auth:sign-in"),
        {"email": "staff@akah.org", "password": STAFF_PASSWORD},
        format="json",
    )

    assert response.json()["user"]["theme"] == "dark"


def test_switching_back_to_light(client_for, staff_user):
    client = client_for(staff_user)
    client.patch(ME_URL, {"theme": "dark"}, format="json")

    assert client.patch(ME_URL, {"theme": "light"}, format="json").json()["theme"] == "light"


def test_unknown_theme_is_refused(client_for, staff_user):
    response = client_for(staff_user).patch(ME_URL, {"theme": "purple"}, format="json")

    assert response.status_code == 400
    assert "theme" in response.json()


def test_notification_emails_can_be_switched_off(client_for, officer):
    response = client_for(officer).patch(ME_URL, {"email_notifications": False}, format="json")

    assert response.json()["email_notifications"] is False


def test_other_fields_cannot_be_changed_this_way(client_for, staff_user):
    client_for(staff_user).patch(
        ME_URL, {"role": "admin", "email": "boss@cryonix.pk"}, format="json"
    )

    staff_user.refresh_from_db()
    assert staff_user.role == "staff"
    assert staff_user.email == "staff@akah.org"


def test_signing_in_is_required(api_client):
    assert api_client.patch(ME_URL, {"theme": "dark"}, format="json").status_code == 401
