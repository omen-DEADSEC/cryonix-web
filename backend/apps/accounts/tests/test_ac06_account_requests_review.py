"""AC-06 (FC-19): a system administrator approves or rejects account requests and gives roles.

Acceptance criteria:
- Waiting requests are listed with name and organisation.
- On approval the user gets one role and an email.
- A rejected request keeps the reason.
"""

import re

import pytest
from django.urls import reverse

from apps.accounts.administration import setup_token
from apps.accounts.models import AccountRequest, User
from apps.accounts.tests.factories import new_test_password
from apps.audit.models import AuditEntry

pytestmark = pytest.mark.django_db

NEW_PASSWORD = new_test_password()

LIST_URL = reverse("users:requests")
SETUP_URL = reverse("auth:account-setup")


@pytest.fixture
def waiting(db):
    return AccountRequest.objects.create(
        full_name="Sana Karim",
        email="sana@gbdma.gov.pk",
        organisation="GB-DMA",
        reason="Duty officer for the Ghizer valley.",
    )


def approve(client, request_obj, **values):
    return client.post(reverse("users:approve", args=[request_obj.pk]), values, format="json")


def reject(client, request_obj, reason):
    return client.post(
        reverse("users:reject", args=[request_obj.pk]), {"reason": reason}, format="json"
    )


def setup_link(mail):
    return re.search(r"/set-up-account/(\S+)", mail.body).group(1)


# ---------- waiting requests are listed with name and organisation ----------


def test_waiting_requests_are_listed(client_for, admin_user, waiting):
    AccountRequest.objects.create(
        full_name="Old",
        email="old@akah.org",
        organisation="AKAH",
        reason="x" * 12,
        status=AccountRequest.Status.REJECTED,
    )

    rows = client_for(admin_user).get(LIST_URL).json()

    assert [row["full_name"] for row in rows] == ["Sana Karim"]
    assert rows[0]["organisation"] == "GB-DMA"
    assert rows[0]["email"] == "sana@gbdma.gov.pk"
    assert rows[0]["reason"].startswith("Duty officer")


def test_decided_requests_can_be_listed_too(client_for, admin_user, waiting):
    reject(client_for(admin_user), waiting, "Not part of the pilot.")

    rows = client_for(admin_user).get(LIST_URL, {"status": "rejected"}).json()

    assert rows[0]["rejection_reason"] == "Not part of the pilot."
    assert rows[0]["decided_by"] == "System Admin"


@pytest.mark.parametrize("who", ["officer", "staff_user"])
def test_only_administrators_review_requests(client_for, request, who, waiting):
    client = client_for(request.getfixturevalue(who))

    assert client.get(LIST_URL).status_code == 403
    assert approve(client, waiting, role="officer").status_code == 403


# ---------- approval: one role and an email ----------


def test_approval_creates_the_account_with_one_role(
    client_for, admin_user, waiting, django_capture_on_commit_callbacks
):
    with django_capture_on_commit_callbacks(execute=True):
        response = approve(client_for(admin_user), waiting, role="officer")

    assert response.status_code == 201
    user = User.objects.get(email="sana@gbdma.gov.pk")
    assert user.role == "officer"
    assert user.full_name == "Sana Karim"
    assert not user.has_usable_password()
    assert response.json()["status"] == "invited"
    waiting.refresh_from_db()
    assert waiting.status == "approved"
    assert waiting.account == user
    assert waiting.decided_by == admin_user


def test_approval_sends_an_email_to_set_the_password(
    client_for, admin_user, waiting, mailoutbox, django_capture_on_commit_callbacks
):
    with django_capture_on_commit_callbacks(execute=True):
        approve(client_for(admin_user), waiting, role="officer")

    assert len(mailoutbox) == 1
    mail = mailoutbox[0]
    assert mail.to == ["sana@gbdma.gov.pk"]
    assert "Authority officer" in mail.body
    assert "https://frontend.test/set-up-account/" in mail.body
    assert "24 hours" in mail.body


def test_staff_need_an_organisation(client_for, admin_user, waiting, akah):
    client = client_for(admin_user)

    refused = approve(client, waiting, role="staff")
    accepted = approve(client, waiting, role="staff", organisation=akah.pk)

    assert refused.status_code == 400
    assert "organisation" in refused.json()
    assert accepted.status_code == 201
    assert User.objects.get(email="sana@gbdma.gov.pk").organisation == akah


def test_role_must_be_a_staff_role(client_for, admin_user, waiting):
    response = approve(client_for(admin_user), waiting, role="community")

    assert response.status_code == 400
    assert "role" in response.json()


def test_a_request_is_decided_only_once(client_for, admin_user, waiting):
    client = client_for(admin_user)
    approve(client, waiting, role="officer")

    again = reject(client, waiting, "Changed my mind.")

    assert again.status_code == 400
    assert "already decided" in again.json()["detail"][0]


def test_approval_is_written_to_the_audit_log(client_for, admin_user, waiting):
    approve(client_for(admin_user), waiting, role="officer")

    entry = AuditEntry.objects.get(action="Approved account request")
    assert entry.target == "Sana Karim · Authority officer"
    assert entry.actor == admin_user


# ---------- the set-up link ----------


def test_link_sets_the_password_once(
    api_client, client_for, admin_user, waiting, mailoutbox, django_capture_on_commit_callbacks
):
    with django_capture_on_commit_callbacks(execute=True):
        approve(client_for(admin_user), waiting, role="officer")
    token = setup_link(mailoutbox[0])
    api_client.force_authenticate(None)

    first = api_client.post(SETUP_URL, {"token": token, "new_password": NEW_PASSWORD})
    second = api_client.post(SETUP_URL, {"token": token, "new_password": new_test_password()})

    assert first.status_code == 200
    assert User.objects.get(email="sana@gbdma.gov.pk").check_password(NEW_PASSWORD)
    assert second.status_code == 400
    assert "not valid any more" in second.json()["token"][0]


def test_link_ends_after_24_hours(api_client, make_user, settings):
    user = make_user(email="new@gbdma.gov.pk", password=None)
    token = setup_token(user)
    settings.ACCOUNT_SETUP_HOURS = 0

    response = api_client.post(SETUP_URL, {"token": token, "new_password": NEW_PASSWORD})

    assert response.status_code == 400


def test_weak_password_is_refused(api_client, make_user):
    user = make_user(email="new@gbdma.gov.pk", password=None)

    response = api_client.post(SETUP_URL, {"token": setup_token(user), "new_password": "12345678"})

    assert response.status_code == 400
    assert "new_password" in response.json()


def test_changed_link_is_refused(api_client, make_user):
    user = make_user(email="new@gbdma.gov.pk", password=None)

    response = api_client.post(
        SETUP_URL, {"token": setup_token(user) + "x", "new_password": NEW_PASSWORD}
    )

    assert response.status_code == 400


# ---------- rejection keeps the reason ----------


def test_rejection_keeps_the_reason(client_for, admin_user, waiting):
    response = reject(client_for(admin_user), waiting, "  Not part of   the pilot.  ")

    assert response.status_code == 200
    waiting.refresh_from_db()
    assert waiting.status == "rejected"
    assert waiting.rejection_reason == "Not part of the pilot."
    assert not User.objects.filter(email="sana@gbdma.gov.pk").exists()
    entry = AuditEntry.objects.get(action="Rejected account request")
    assert entry.target == "Sana Karim · Not part of the pilot."


def test_rejection_needs_a_reason(client_for, admin_user, waiting):
    response = reject(client_for(admin_user), waiting, "no")

    assert response.status_code == 400
    waiting.refresh_from_db()
    assert waiting.status == "waiting"


def test_a_rejected_person_may_ask_again(api_client, client_for, admin_user, waiting):
    reject(client_for(admin_user), waiting, "Use your office email.")
    api_client.force_authenticate(None)

    response = api_client.post(
        reverse("accounts:request"),
        {
            "full_name": "Sana Karim",
            "email": "sana@gbdma.gov.pk",
            "organisation": "GB-DMA",
            "reason": "Duty officer for the Ghizer valley.",
        },
        format="json",
    )

    assert response.status_code == 201


# ---------- invite user (Figma W21) ----------


def test_invite_makes_an_account_and_emails_it(
    client_for, admin_user, mailoutbox, django_capture_on_commit_callbacks
):
    with django_capture_on_commit_callbacks(execute=True):
        response = client_for(admin_user).post(
            reverse("users:invite"),
            {"email": "Rafiq@PDMA.gov.pk", "full_name": "Rafiq Shah", "role": "officer"},
            format="json",
        )

    assert response.status_code == 201
    assert User.objects.get(email="rafiq@pdma.gov.pk").role == "officer"
    assert mailoutbox[0].to == ["rafiq@pdma.gov.pk"]
    assert AuditEntry.objects.filter(action="Invited user").exists()


@pytest.mark.parametrize(
    ("email", "message"),
    [("someone@gmail.com", "official email"), ("officer@gbdma.gov.pk", "already exists")],
)
def test_invite_checks_the_email(client_for, admin_user, officer, email, message):
    response = client_for(admin_user).post(
        reverse("users:invite"),
        {"email": email, "full_name": "Someone", "role": "officer"},
        format="json",
    )

    assert response.status_code == 400
    assert message in response.json()["email"][0]


def test_a_long_reason_is_kept_in_full(client_for, admin_user, waiting):
    reason = "Not known at this office. " * 18

    assert reject(client_for(admin_user), waiting, reason).status_code == 200

    waiting.refresh_from_db()
    assert waiting.rejection_reason == reason.strip()
    entry = AuditEntry.objects.get(action="Rejected account request")
    assert len(entry.target) == 200
    assert entry.details["reason"] == reason.strip()


# ---------- an invited person who missed the 24 hours ----------


def invite_again(client, user):
    return client.post(reverse("users:invite-again", args=[user.pk]))


def test_invitation_is_sent_again_and_the_old_link_stops(
    client_for, admin_user, waiting, mailoutbox, django_capture_on_commit_callbacks
):
    client = client_for(admin_user)
    with django_capture_on_commit_callbacks(execute=True):
        approve(client, waiting, role="officer")
    user = User.objects.get(email="sana@gbdma.gov.pk")

    assert invite_again(client, user).status_code == 200

    old, new = (setup_link(mail) for mail in mailoutbox)
    password = {"new_password": NEW_PASSWORD}
    assert client.post(SETUP_URL, {"token": old, **password}).status_code == 400
    assert client.post(SETUP_URL, {"token": new, **password}).status_code == 200
    assert AuditEntry.objects.filter(action="Sent invitation again").count() == 1


def test_no_new_invitation_for_someone_with_a_password(client_for, admin_user, officer):
    response = invite_again(client_for(admin_user), officer)

    assert response.status_code == 400
    assert "already set up" in response.json()["detail"][0]


def test_the_administrator_is_told_when_the_email_fails(client_for, admin_user, monkeypatch):
    invited = User.objects.create_user(email="new@akah.org", full_name="New", role="officer")
    monkeypatch.setattr("apps.accounts.administration.deliver", lambda **kwargs: False)

    response = invite_again(client_for(admin_user), invited)

    assert response.status_code == 400
    assert "could not be sent" in response.json()["detail"][0]


def test_only_administrators_send_invitations_again(client_for, officer):
    assert invite_again(client_for(officer), officer).status_code == 403
