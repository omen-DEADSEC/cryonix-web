"""AC-07 (FC-20): a system administrator changes a user's role or switches an account off.

Acceptance criteria:
- A role change takes effect at the next sign-in.
- A switched-off account cannot sign in, but its past actions stay in the log.
"""

import pytest
from django.urls import reverse
from rest_framework.authtoken.models import Token

from apps.accounts.models import User
from apps.accounts.tests.factories import STAFF_PASSWORD
from apps.audit.models import AuditEntry
from apps.audit.services import record

pytestmark = pytest.mark.django_db

LIST_URL = reverse("users:list")


def change(client, user, **values):
    return client.patch(reverse("users:detail", args=[user.pk]), values, format="json")


def sign_in(api_client, email):
    api_client.force_authenticate(None)
    return api_client.post(
        reverse("auth:sign-in"), {"email": email, "password": STAFF_PASSWORD}, format="json"
    )


# ---------- the users list (Figma W21) ----------


def test_lists_staff_with_role_organisation_valleys_and_status(
    client_for, admin_user, officer, staff_user, community_user
):
    rows = {row["email"]: row for row in client_for(admin_user).get(LIST_URL).json()}

    assert set(rows) == {"admin@cryonix.pk", "officer@gbdma.gov.pk", "staff@akah.org"}
    assert rows["staff@akah.org"]["organisation_name"] == "AKAH"
    assert rows["staff@akah.org"]["valleys"] == "Chitral, Ghizer"
    assert rows["officer@gbdma.gov.pk"]["valleys"] == "All"
    assert rows["officer@gbdma.gov.pk"]["status"] == "active"


def test_search_and_role_filter(client_for, admin_user, officer, staff_user):
    client = client_for(admin_user)

    by_role = client.get(LIST_URL, {"role": "staff"}).json()
    by_text = client.get(LIST_URL, {"q": "gbdma"}).json()

    assert [row["email"] for row in by_role] == ["staff@akah.org"]
    assert [row["email"] for row in by_text] == ["officer@gbdma.gov.pk"]


# ---------- a role change takes effect at the next sign-in ----------


def test_role_change_signs_the_user_out(api_client, client_for, admin_user, officer, akah):
    Token.objects.create(user=officer)

    response = change(client_for(admin_user), officer, role="staff", organisation=akah.pk)

    assert response.status_code == 200
    officer.refresh_from_db()
    assert officer.role == "staff"
    assert not Token.objects.filter(user=officer).exists()


def test_next_sign_in_uses_the_new_role(api_client, client_for, admin_user, officer, akah):
    change(client_for(admin_user), officer, role="staff", organisation=akah.pk)

    user = sign_in(api_client, "officer@gbdma.gov.pk").json()["user"]

    assert user["role"] == "staff"
    assert user["home_path"] == "/staff-home"
    assert "create_alerts" not in user["permissions"]


def test_role_change_is_logged(client_for, admin_user, officer):
    change(client_for(admin_user), officer, role="admin")

    entry = AuditEntry.objects.get(action="Changed role")
    assert entry.target == "Test Officer: Authority officer → System administrator"


def test_staff_role_needs_an_organisation(client_for, admin_user, officer):
    response = change(client_for(admin_user), officer, role="staff")

    assert response.status_code == 400
    assert "organisation" in response.json()
    officer.refresh_from_db()
    assert officer.role == "officer"


def test_organisation_change_is_saved_and_logged(client_for, admin_user, staff_user):
    from apps.organisations.models import Organisation

    gbdma = Organisation.objects.get(name="GB-DMA")

    change(client_for(admin_user), staff_user, organisation=gbdma.pk)

    staff_user.refresh_from_db()
    assert staff_user.organisation == gbdma
    assert AuditEntry.objects.get(action="Changed organisation").target == (
        "Field Coordinator: AKAH → GB-DMA"
    )


# ---------- a switched-off account cannot sign in; its actions stay ----------


def test_switched_off_account_cannot_sign_in(api_client, client_for, admin_user, officer):
    change(client_for(admin_user), officer, is_active=False)

    response = sign_in(api_client, "officer@gbdma.gov.pk")

    assert response.status_code == 400
    assert User.objects.get(pk=officer.pk).is_active is False


def test_switching_off_ends_current_sign_ins(client_for, admin_user, officer):
    Token.objects.create(user=officer)

    change(client_for(admin_user), officer, is_active=False)

    assert not Token.objects.filter(user=officer).exists()


def test_past_actions_stay_in_the_log(client_for, admin_user, officer):
    record(officer, AuditEntry.Category.ALERTS, "Sent alert", "Ghizer valley · Watch")

    change(client_for(admin_user), officer, is_active=False)

    entry = AuditEntry.objects.get(action="Sent alert")
    assert entry.actor == officer
    assert entry.actor_name == "Test Officer"
    assert AuditEntry.objects.filter(action="Switched account off").exists()


def test_switched_off_account_can_be_switched_on(api_client, client_for, admin_user, officer):
    client = client_for(admin_user)
    change(client, officer, is_active=False)
    change(client, officer, is_active=True)

    assert sign_in(api_client, "officer@gbdma.gov.pk").status_code == 200
    assert AuditEntry.objects.filter(action="Switched account on").exists()


# ---------- safeguards ----------


def test_admin_cannot_change_own_role_or_switch_self_off(client_for, admin_user, make_user):
    make_user(email="admin2@cryonix.pk", role="admin")
    client = client_for(admin_user)

    assert change(client, admin_user, role="officer").status_code == 400
    assert change(client, admin_user, is_active=False).status_code == 400


def test_last_active_admin_is_kept(client_for, make_user):
    first = make_user(email="admin1@cryonix.pk", role="admin")
    second = make_user(email="admin2@cryonix.pk", role="admin")
    client = client_for(first)
    change(client, second, is_active=False)

    second.is_active = True
    second.save()
    first.is_active = False
    first.save()
    response = change(client_for(second), first, role="officer")

    assert response.status_code == 200  # first is off already, so second stays the last admin
    assert change(client_for(second), second, is_active=False).status_code == 400


@pytest.mark.parametrize("who", ["officer", "staff_user"])
def test_only_administrators_change_users(client_for, request, who, officer):
    response = change(client_for(request.getfixturevalue(who)), officer, role="admin")

    assert response.status_code == 403
    officer.refresh_from_db()
    assert officer.role == "officer"


def test_community_accounts_are_not_managed_here(client_for, admin_user, community_user):
    assert change(client_for(admin_user), community_user, role="officer").status_code == 404
