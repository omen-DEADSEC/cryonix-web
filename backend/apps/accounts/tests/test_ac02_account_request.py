"""AC-02 (FC-15): a site visitor can request a staff account on the web.

Acceptance criteria:
- The form asks for name, official email, organisation and reason.
- The request is saved as waiting and the administrator is told.
- The visitor sees a message that the request was received.
"""

import pytest
from django.urls import reverse
from rest_framework.throttling import ScopedRateThrottle

from apps.accounts.models import AccountRequest

pytestmark = pytest.mark.django_db

URL = reverse("accounts:request")


@pytest.fixture
def form():
    return {
        "full_name": "Sana Karim",
        "email": "Sana.Karim@AKAH.org",
        "organisation": "Aga Khan Agency for Habitat",
        "reason": "I coordinate shelters in Ghizer and need to see the lake status.",
    }


def test_saves_the_request_as_waiting(api_client, form):
    response = api_client.post(URL, form, format="json")

    assert response.status_code == 201
    saved = AccountRequest.objects.get()
    assert saved.status == AccountRequest.Status.WAITING
    assert saved.email == "sana.karim@akah.org"  # stored in lower case
    assert saved.organisation == "Aga Khan Agency for Habitat"


def test_tells_the_visitor_the_request_was_received(api_client, form):
    response = api_client.post(URL, form, format="json")

    assert "request was received" in response.json()["detail"]


def test_tells_every_active_administrator(api_client, form, admin_user, make_user, mailoutbox):
    from apps.accounts.models import Role

    make_user(email="second.admin@cryonix.pk", role=Role.ADMIN)
    make_user(email="off.admin@cryonix.pk", role=Role.ADMIN, is_active=False)

    api_client.post(URL, form, format="json")

    assert len(mailoutbox) == 1
    message = mailoutbox[0]
    assert set(message.to) == {"admin@cryonix.pk", "second.admin@cryonix.pk"}
    assert "Sana Karim" in message.subject
    assert "Aga Khan Agency for Habitat" in message.body


def test_also_tells_the_configured_admin_addresses(api_client, form, settings, mailoutbox):
    settings.ADMINS = [("Ops", "ops@cryonix.pk")]

    api_client.post(URL, form, format="json")

    assert mailoutbox[0].to == ["ops@cryonix.pk"]


@pytest.mark.parametrize("missing", ["full_name", "email", "organisation", "reason"])
def test_every_field_is_required(api_client, form, missing):
    del form[missing]

    response = api_client.post(URL, form, format="json")

    assert response.status_code == 400
    assert missing in response.json()
    assert not AccountRequest.objects.exists()


def test_rejects_a_personal_email_address(api_client, form):
    form["email"] = "sana.karim@gmail.com"

    response = api_client.post(URL, form, format="json")

    assert response.status_code == 400
    assert "official email" in response.json()["email"][0]


def test_rejects_a_second_waiting_request_for_the_same_email(api_client, form):
    api_client.post(URL, form, format="json")

    response = api_client.post(URL, form, format="json")

    assert response.status_code == 400
    assert "already waiting" in response.json()["email"][0]
    assert AccountRequest.objects.count() == 1


def test_rejects_an_email_that_already_has_an_account(api_client, form, make_user):
    make_user(email="sana.karim@akah.org")

    response = api_client.post(URL, form, format="json")

    assert response.status_code == 400
    assert "already exists" in response.json()["email"][0]


def test_asks_for_a_real_reason(api_client, form):
    form["reason"] = "access"

    response = api_client.post(URL, form, format="json")

    assert response.status_code == 400
    assert "reason" in response.json()


def test_limits_requests_from_one_address(api_client, form, monkeypatch):
    rates = {**ScopedRateThrottle.THROTTLE_RATES, "account_request": "2/hour"}
    monkeypatch.setattr(ScopedRateThrottle, "THROTTLE_RATES", rates)
    for number in range(2):
        api_client.post(URL, {**form, "email": f"person{number}@akah.org"}, format="json")

    response = api_client.post(URL, {**form, "email": "person9@akah.org"}, format="json")

    assert response.status_code == 429


@pytest.mark.parametrize("name", ["12345", "...."])
def test_the_name_needs_letters(api_client, form, name):
    answer = api_client.post(URL, {**form, "full_name": name}, format="json")

    assert "at least 2 letters" in answer.json()["full_name"][0]


def test_administrators_see_the_request_in_the_dashboard(
    api_client, client_for, form, admin_user, officer
):
    api_client.post(URL, form, format="json")

    seen = client_for(admin_user).get("/api/notifications/").json()
    assert seen["results"][0]["title"] == "Sana Karim asks for an account"
    assert seen["results"][0]["link"] == "/users"
    assert seen["waiting"]["users"] == 1

    seen = client_for(officer).get("/api/notifications/").json()
    assert seen["results"] == []
    assert seen["waiting"] == {"review": 0}
