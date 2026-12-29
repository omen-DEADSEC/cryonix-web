"""DR-05 (FC-96): a system administrator changes settings such as thresholds, valleys and
report intervals.

Acceptance criteria:
- Each value is checked before it is saved.
- Each change is written to the audit log.
"""

import csv
import io

import pytest
from django.urls import reverse

from apps.audit.models import AuditEntry
from apps.lakes.models import Lake
from apps.places.models import Valley
from apps.system_settings.services import load_settings

pytestmark = pytest.mark.django_db

URL = reverse("system_settings:detail")
AUDIT_URL = reverse("audit:list")


def real_entries():
    return AuditEntry.objects.filter(is_sample=False)


def save(client, **values):
    return client.put(URL, values, format="json")


# ---------- reading ----------


def test_admin_sees_the_current_settings(client_for, admin_user, ghizer, chitral):
    body = client_for(admin_user).get(URL).json()

    assert body["advisory_growth_percent"] == 5
    assert body["watch_growth_percent"] == 10
    assert body["shelter_filling_percent"] == 90
    assert body["node_report_minutes"] == 15
    assert body["watch_message"].startswith("Be ready to move.")
    assert body["active_valleys"] == sorted([ghizer.pk, chitral.pk])


@pytest.mark.parametrize("who", ["officer", "staff_user", "community_user"])
def test_only_system_administrators_may_open_settings(client_for, request, who):
    client = client_for(request.getfixturevalue(who))

    assert client.get(URL).status_code == 403
    assert save(client, advisory_growth_percent=6).status_code == 403
    assert load_settings().advisory_growth_percent == 5


# ---------- each change is written to the audit log ----------


def test_change_is_saved_and_written_to_the_audit_log(client_for, admin_user):
    response = save(client_for(admin_user), advisory_growth_percent=7)

    assert response.status_code == 200
    assert response.json()["changes_logged"] == 1
    assert load_settings().advisory_growth_percent == 7
    entry = real_entries().get()
    assert entry.actor == admin_user
    assert entry.actor_role == "admin"
    assert entry.category == "settings"
    assert entry.action == "Changed threshold"
    assert entry.target == "Advisory: 5% → 7%"
    assert entry.details == {"field": "advisory_growth_percent", "old": 5, "new": 7}


def test_one_entry_per_changed_value(client_for, admin_user):
    save(
        client_for(admin_user),
        advisory_growth_percent=6,
        node_report_minutes=30,
        lora_enabled=False,
        warning_message="Go to your safe point now. Do not cross the river.",
    )

    targets = set(real_entries().values_list("target", flat=True))
    assert targets == {
        "Advisory: 5% → 6%",
        "Node report: 15 min → 30 min",
        "LoRa mesh: on → off",
        "Warning",
    }


def test_unchanged_values_write_nothing(client_for, admin_user):
    current = client_for(admin_user).get(URL).json()

    response = save(client_for(admin_user), **current)

    assert response.status_code == 200
    assert response.json()["changes_logged"] == 0
    assert not real_entries().exists()


def test_turning_a_valley_off_is_saved_and_logged(client_for, admin_user, ghizer, chitral):
    save(client_for(admin_user), active_valleys=[ghizer.pk])

    chitral.refresh_from_db()
    assert chitral.is_pilot is False
    entry = real_entries().get()
    assert (entry.action, entry.target) == ("Turned valley off", "Chitral valley")


def test_turning_a_valley_on_is_logged(client_for, admin_user, ghizer):
    hunza = Valley.objects.create(name="Hunza", district="Hunza")

    save(client_for(admin_user), active_valleys=[ghizer.pk, hunza.pk])

    actions = set(real_entries().values_list("action", "target"))
    assert ("Turned valley on", "Hunza valley") in actions


# ---------- each value is checked before it is saved ----------


def test_watch_must_be_above_advisory(client_for, admin_user):
    response = save(client_for(admin_user), advisory_growth_percent=12)

    assert response.status_code == 400
    assert "Watch must be higher than Advisory" in response.json()["watch_growth_percent"][0]
    assert load_settings().advisory_growth_percent == 5
    assert not real_entries().exists()


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("advisory_growth_percent", 0),
        ("watch_growth_percent", 101),
        ("shelter_filling_percent", 40),
        ("node_report_minutes", 2),
        ("node_silent_after_missed", 11),
        ("satellite_check_hours", 200),
        ("advisory_growth_percent", "five"),
        ("lora_enabled", "maybe"),
    ],
)
def test_values_out_of_range_are_refused(client_for, admin_user, field, value):
    response = save(client_for(admin_user), **{field: value})

    assert response.status_code == 400
    assert field in response.json()
    assert not real_entries().exists()


def test_message_must_fit_one_sms(client_for, admin_user):
    response = save(client_for(admin_user), watch_message="x" * 161)

    assert response.status_code == 400
    assert "watch_message" in response.json()


def test_message_must_not_be_too_short(client_for, admin_user):
    response = save(client_for(admin_user), all_clear_message="   Safe   ")

    assert response.status_code == 400
    assert "at least 10 characters" in response.json()["all_clear_message"][0]


def test_message_is_saved_without_extra_spaces(client_for, admin_user):
    save(client_for(admin_user), watch_message="  Be ready to move to high ground.  ")

    assert load_settings().watch_message == "Be ready to move to high ground."


def test_at_least_one_channel_stays_on(client_for, admin_user):
    response = save(
        client_for(admin_user), lora_enabled=False, app_enabled=False, cell_broadcast_enabled=False
    )

    assert response.status_code == 400
    assert "at least one alert channel" in response.json()["channels"][0]
    assert load_settings().lora_enabled is True


def test_at_least_one_valley_stays_active(client_for, admin_user):
    response = save(client_for(admin_user), active_valleys=[])

    assert response.status_code == 400
    assert Valley.objects.filter(is_pilot=True).count() == 2


def test_unknown_valley_is_refused(client_for, admin_user):
    response = save(client_for(admin_user), active_valleys=[99999])

    assert response.status_code == 400
    assert "active_valleys" in response.json()


def test_nothing_is_saved_when_one_value_is_wrong(client_for, admin_user):
    response = save(client_for(admin_user), node_report_minutes=30, shelter_filling_percent=10)

    assert response.status_code == 400
    assert load_settings().node_report_minutes == 15


# ---------- the audit log page (W25) ----------


def test_audit_log_lists_newest_first_with_sample_rows_marked(client_for, admin_user):
    save(client_for(admin_user), advisory_growth_percent=6)

    rows = client_for(admin_user).get(AUDIT_URL).json()["results"]

    assert rows[0]["target"] == "Advisory: 5% → 6%"
    assert rows[0]["actor_role_label"] == "System administrator"
    assert rows[0]["is_sample"] is False
    assert all(row["is_sample"] for row in rows[1:])


def test_audit_log_filters_by_category(client_for, admin_user):
    save(client_for(admin_user), advisory_growth_percent=6)

    rows = client_for(admin_user).get(AUDIT_URL, {"category": "settings"}).json()["results"]

    assert [row["category"] for row in rows] == ["settings"]


def test_unknown_category_is_refused(client_for, admin_user):
    response = client_for(admin_user).get(AUDIT_URL, {"category": "weather"})

    assert response.status_code == 400


def test_audit_log_is_exported_as_csv(client_for, admin_user):
    save(client_for(admin_user), advisory_growth_percent=6)

    response = client_for(admin_user).get(reverse("audit:export"), {"category": "settings"})

    rows = list(csv.reader(io.StringIO(response.content.decode())))
    assert response["Content-Type"].startswith("text/csv")
    assert rows[0] == ["Time", "User", "Role", "Category", "Action", "Target", "Sample"]
    assert rows[1][4:6] == ["Changed threshold", "Advisory: 5% → 6%"]


def test_officers_may_read_the_audit_log(client_for, officer):
    """The role table (AC-09, Figma W22) gives "View audit log" to officers too."""
    client = client_for(officer)

    assert client.get(AUDIT_URL).status_code == 200
    assert client.get(reverse("audit:export")).status_code == 200


def test_organisation_staff_may_not_read_the_audit_log(client_for, staff_user):
    client = client_for(staff_user)

    assert client.get(AUDIT_URL).status_code == 403
    assert client.get(reverse("audit:export")).status_code == 403


def test_entry_stays_readable_after_the_user_is_removed(client_for, admin_user):
    save(client_for(admin_user), advisory_growth_percent=6)
    admin_user.delete()

    entry = real_entries().get()
    assert entry.actor is None
    assert entry.actor_name == "System Admin"


@pytest.mark.parametrize("value", [None, ""])
def test_an_empty_number_says_what_to_do(client_for, admin_user, value):
    answer = save(client_for(admin_user), advisory_growth_percent=value)

    assert answer.status_code == 400
    assert answer.json()["advisory_growth_percent"][0].startswith("Enter a")


def test_the_rain_limit_may_stay_empty(client_for, admin_user):
    assert save(client_for(admin_user), heavy_rain_mm=None).status_code == 200
    assert load_settings().heavy_rain_mm is None


def test_switching_a_valley_off_ends_its_watch(client_for, admin_user, officer, chitral):
    save(client_for(admin_user), active_valleys=[chitral.pk])

    assert Lake.objects.get(code="L-001").level == "advisory"  # was Watch
    assert Lake.objects.get(code="L-004").level == "warning"
    entry = AuditEntry.objects.filter(action="Watch ended").first()
    assert entry.details["why"] == "The valley was switched off in Settings."
