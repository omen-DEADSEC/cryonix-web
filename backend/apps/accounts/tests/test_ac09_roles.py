"""AC-09 (FC-22): a system administrator sees what each role is allowed to do.

Acceptance criteria:
- A table shows each role against each action.
- Actions that a role may not do are hidden in the menus and refused by the server.
"""

import pytest
from django.urls import reverse

from apps.accounts.roles import ACTION_LABELS, PERMISSIONS, Action

pytestmark = pytest.mark.django_db

URL = reverse("users:roles")


def test_table_shows_each_role_against_each_action(client_for, admin_user):
    body = client_for(admin_user).get(URL).json()

    assert [action["key"] for action in body["actions"]] == list(ACTION_LABELS)
    assert [role["key"] for role in body["roles"]] == ["admin", "officer", "staff", "community"]
    allowed = {role["key"]: set(role["allowed"]) for role in body["roles"]}
    assert allowed["admin"] == set(ACTION_LABELS)
    assert allowed["community"] == {Action.VIEW_LAKES}


def test_table_matches_the_design(client_for, admin_user):
    """Figma W22: who may review lakes, create alerts, manage users and read the log."""
    allowed = {
        role["key"]: set(role["allowed"])
        for role in client_for(admin_user).get(URL).json()["roles"]
    }

    assert Action.REVIEW_LAKES in allowed["officer"]
    assert Action.REVIEW_LAKES not in allowed["staff"]
    assert Action.CREATE_ALERTS in allowed["officer"]
    assert Action.CREATE_ALERTS not in allowed["staff"]
    assert Action.MANAGE_SHELTERS in allowed["staff"]
    assert Action.VIEW_AUDIT_LOG in allowed["officer"]
    assert Action.MANAGE_USERS not in allowed["officer"]
    assert Action.CHANGE_SETTINGS not in allowed["officer"]


def test_signed_in_user_gets_their_actions_for_the_menus(client_for, staff_user):
    permissions = client_for(staff_user).get(reverse("auth:me")).json()["permissions"]

    assert permissions == [action for action in ACTION_LABELS if action in PERMISSIONS["staff"]]


# Endpoint -> the action that guards it. Each role not allowed that action must get 403.
GUARDED = [
    ("users:list", Action.MANAGE_USERS),
    ("users:roles", Action.MANAGE_USERS),
    ("organisations:list", Action.MANAGE_USERS),
    ("system_settings:detail", Action.CHANGE_SETTINGS),
    ("audit:list", Action.VIEW_AUDIT_LOG),
    ("reports:list", Action.DOWNLOAD_REPORTS),
]


@pytest.mark.parametrize(("url_name", "action"), GUARDED)
@pytest.mark.parametrize("who", ["admin_user", "officer", "staff_user"])
def test_server_follows_the_table(client_for, request, who, url_name, action):
    user = request.getfixturevalue(who)

    status = client_for(user).get(reverse(url_name)).status_code

    assert status == (200 if action in PERMISSIONS[user.role] else 403)


def test_switched_off_users_may_do_nothing(make_user):
    from apps.accounts.roles import may

    user = make_user(email="off@cryonix.pk", role="admin", is_active=False)

    assert may(user, Action.VIEW_LAKES) is False


def test_only_administrators_see_the_table(client_for, officer):
    assert client_for(officer).get(URL).status_code == 403
