"""AC-10 (FC-23): a system administrator reads the audit log of important actions.

Acceptance criteria:
- Sign-ins, role changes, lake reviews and alert actions are saved with user and time.
  (Lake reviews and alerts are built in later sprints; they write with the same `record`.)
- The log can be filtered by user, action and date.
- Log entries cannot be edited.
"""

from datetime import datetime
from unittest import mock

import pytest
from django.db import DatabaseError, transaction
from django.urls import reverse
from django.utils import timezone

from apps.accounts.tests.factories import STAFF_PASSWORD
from apps.audit.models import AuditEntry
from apps.audit.services import record

pytestmark = pytest.mark.django_db

URL = reverse("audit:list")


def real():
    return AuditEntry.objects.filter(is_sample=False)


def rows(client, **params):
    return client.get(URL, params).json()["results"]


# ---------- what is saved, with user and time ----------


def test_sign_in_is_saved_with_user_and_time(api_client, officer):
    api_client.post(
        reverse("auth:sign-in"),
        {"email": "officer@gbdma.gov.pk", "password": STAFF_PASSWORD},
        format="json",
    )

    entry = real().get(action="Signed in")
    assert entry.actor == officer
    assert entry.actor_role == "officer"
    assert (timezone.now() - entry.created_at).total_seconds() < 60


def test_lock_after_wrong_passwords_is_saved(api_client, officer):
    for _ in range(5):
        api_client.post(
            reverse("auth:sign-in"),
            {"email": "officer@gbdma.gov.pk", "password": "wrong"},
            format="json",
        )

    assert real().filter(action="Locked after wrong passwords", actor=officer).count() == 1


def test_wrong_password_alone_is_not_logged(api_client, officer):
    api_client.post(
        reverse("auth:sign-in"),
        {"email": "officer@gbdma.gov.pk", "password": "wrong"},
        format="json",
    )

    assert not real().exists()


def test_role_change_is_saved(client_for, admin_user, officer):
    client_for(admin_user).patch(
        reverse("users:detail", args=[officer.pk]), {"role": "admin"}, format="json"
    )

    assert real().get(action="Changed role").actor == admin_user


def test_alert_and_review_actions_use_the_same_log(officer):
    record(officer, AuditEntry.Category.LEVELS, "Confirmed flagged lake", "L-001")
    record(officer, AuditEntry.Category.ALERTS, "Sent alert", "Ghizer valley · Watch")

    assert set(real().values_list("category", flat=True)) == {"levels", "alerts"}


# ---------- filters: user, action and date ----------


@pytest.fixture
def history(admin_user, officer):
    entries = [
        (admin_user, "settings", "Changed threshold", "Advisory: 5% → 6%", "2026-12-01 09:00"),
        (officer, "alerts", "Sent alert", "Ghizer valley · Watch", "2026-12-05 10:42"),
        (officer, "levels", "Confirmed flagged lake", "L-001", "2026-12-10 10:41"),
    ]
    for actor, category, action, target, when in entries:
        moment = timezone.make_aware(datetime.strptime(when, "%Y-%m-%d %H:%M"))
        # The entry is written "at" that time; it is never changed afterwards
        with mock.patch("django.utils.timezone.now", return_value=moment):
            record(actor, category, action, target)


def test_filter_by_user(client_for, admin_user, officer, history):
    found = rows(client_for(admin_user), actor=officer.pk)

    assert {row["action"] for row in found} == {"Sent alert", "Confirmed flagged lake"}


def test_filter_by_action(client_for, admin_user, history):
    client = client_for(admin_user)

    assert [row["action"] for row in rows(client, category="alerts") if not row["is_sample"]] == [
        "Sent alert"
    ]
    assert [row["action"] for row in rows(client, q="threshold")] == ["Changed threshold"]


def test_filter_by_date(client_for, admin_user, history):
    found = rows(client_for(admin_user), start="2026-12-04", end="2026-12-06")

    assert [row["action"] for row in found] == ["Sent alert"]


def test_filters_combine(client_for, admin_user, officer, history):
    found = rows(client_for(admin_user), actor=officer.pk, start="2026-12-08")

    assert [row["action"] for row in found] == ["Confirmed flagged lake"]


def test_reversed_dates_are_refused(client_for, admin_user):
    response = client_for(admin_user).get(URL, {"start": "2026-12-10", "end": "2026-12-01"})

    assert response.status_code == 400
    assert "end" in response.json()


def test_people_for_the_user_filter(client_for, admin_user, officer, history):
    people = client_for(admin_user).get(reverse("audit:actors")).json()

    assert {person["name"] for person in people} == {"System Admin", "Test Officer"}


def test_export_uses_the_same_filters(client_for, admin_user, officer, history):
    response = client_for(admin_user).get(reverse("audit:export"), {"actor": officer.pk})

    lines = response.content.decode().strip().splitlines()
    assert len(lines) == 3  # heading + the officer's two entries


# ---------- entries cannot be edited ----------


def test_entries_cannot_be_changed_through_the_model(officer):
    entry = record(officer, AuditEntry.Category.ALERTS, "Sent alert", "Ghizer")
    entry.action = "Nothing happened"

    with pytest.raises(PermissionError):
        entry.save()
    with pytest.raises(PermissionError):
        entry.delete()


def test_database_refuses_changes_and_deletes(officer):
    entry = record(officer, AuditEntry.Category.ALERTS, "Sent alert", "Ghizer")

    with pytest.raises(DatabaseError), transaction.atomic():
        AuditEntry.objects.filter(pk=entry.pk).update(action="Nothing happened")
    with pytest.raises(DatabaseError), transaction.atomic():
        AuditEntry.objects.filter(pk=entry.pk).delete()

    assert AuditEntry.objects.get(pk=entry.pk).action == "Sent alert"


def test_api_has_no_way_to_edit(client_for, admin_user, officer):
    entry = record(officer, AuditEntry.Category.ALERTS, "Sent alert", "Ghizer")
    client = client_for(admin_user)

    assert client.put(URL, {"id": entry.pk}).status_code == 405
    assert client.delete(URL).status_code == 405


def test_exported_names_cannot_run_as_formulas(client_for, admin_user, officer):
    record(officer, AuditEntry.Category.USERS, "Rejected account request", '=HYPERLINK("x")')

    text = client_for(admin_user).get(reverse("audit:export")).content.decode()

    assert "\"'=HYPERLINK(" in text


def test_a_text_that_is_too_long_is_cut_not_refused(officer):
    entry = record(officer, AuditEntry.Category.USERS, "Test", "x" * 300)

    assert len(entry.target) == 200
    assert entry.target.endswith("…")
