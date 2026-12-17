"""DR-04 (FC-95): an authority officer gets a notification when a lake is flagged or a node
goes silent.

Acceptance criteria (web part; the app part comes with the Android work):
- The notification appears in the dashboard and by email.
- It opens the item it is about.

Sprint 1: lakes and nodes are sample data; `make_test_notice` raises the events.
"""

from datetime import timedelta

import pytest
from django.core.management import CommandError, call_command
from django.urls import reverse
from django.utils import timezone

from apps.monitoring import services as monitoring
from apps.notifications import services
from apps.notifications.models import Notification

pytestmark = pytest.mark.django_db

LIST_URL = reverse("notifications:list")


@pytest.fixture
def everyone(officer, admin_user, staff_user, community_user):
    return {
        "officer": officer,
        "admin": admin_user,
        "staff": staff_user,
        "community": community_user,
    }


# ---------- who gets a notice ----------


def test_flagged_lake_reaches_admins_officers_and_staff(everyone):
    services.lake_flagged("L-001", "watch")

    told = set(Notification.objects.values_list("recipient__email", flat=True))
    assert told == {"officer@gbdma.gov.pk", "admin@cryonix.pk", "staff@akah.org"}


def test_silent_node_reaches_admins_and_officers_only(everyone):
    services.node_silent("R-03")

    told = set(Notification.objects.values_list("recipient__email", flat=True))
    assert told == {"officer@gbdma.gov.pk", "admin@cryonix.pk"}


def test_switched_off_accounts_get_nothing(everyone):
    everyone["officer"].is_active = False
    everyone["officer"].save()

    services.lake_flagged("L-001", "watch")

    assert not Notification.objects.filter(recipient=everyone["officer"]).exists()


def test_notice_says_what_happened(officer):
    services.lake_flagged("L-004", "warning")

    notice = Notification.objects.get()
    assert notice.title == "L-004 Golen Gol upper lake moved to Warning"
    assert "Chitral valley" in notice.body
    assert notice.kind == Notification.Kind.LAKE


@pytest.mark.parametrize(("code", "level"), [("L-999", "watch"), ("L-001", "flood")])
def test_unknown_lake_or_level_is_refused(officer, code, level):
    with pytest.raises(ValueError):
        services.lake_flagged(code, level)


def test_unknown_node_is_refused(officer):
    with pytest.raises(ValueError):
        services.node_silent("X-00")


# ---------- appears by email ----------


def test_every_recipient_with_emails_on_gets_one(
    everyone, mailoutbox, django_capture_on_commit_callbacks
):
    with django_capture_on_commit_callbacks(execute=True):
        services.lake_flagged("L-001", "watch")

    assert sorted(mail.to[0] for mail in mailoutbox) == [
        "admin@cryonix.pk",
        "officer@gbdma.gov.pk",
        "staff@akah.org",
    ]


def test_notice_is_emailed_with_a_link_to_the_item(
    officer, mailoutbox, django_capture_on_commit_callbacks
):
    # Emails go out once the notices are saved (after the database commit)
    with django_capture_on_commit_callbacks(execute=True):
        services.lake_flagged("L-001", "watch")

    assert len(mailoutbox) == 1
    mail = mailoutbox[0]
    assert mail.to == ["officer@gbdma.gov.pk"]
    assert mail.subject == "Cryonix: L-001 Badswat upper lake moved to Watch"
    assert "https://frontend.test/lakes/L-001" in mail.body
    assert Notification.objects.get().emailed is True


def test_no_email_when_the_user_switched_emails_off(
    officer, mailoutbox, django_capture_on_commit_callbacks
):
    officer.email_notifications = False
    officer.save()

    with django_capture_on_commit_callbacks(execute=True) as callbacks:
        services.node_silent("R-03")

    assert callbacks == []

    assert mailoutbox == []
    notice = Notification.objects.get()
    assert notice.emailed is False  # still shown in the dashboard


# ---------- appears in the dashboard ----------


def test_bell_shows_own_notices_and_unread_count(client_for, officer, admin_user):
    services.lake_flagged("L-001", "watch")
    services.node_silent("R-03")

    body = client_for(officer).get(LIST_URL).json()

    assert body["unread"] == 2
    assert [item["kind"] for item in body["results"]] == ["node", "lake"]  # newest first
    assert Notification.objects.count() == 4  # the admin has their own two


def test_opening_a_notice_marks_it_read(client_for, officer):
    services.lake_flagged("L-001", "watch")
    notice = Notification.objects.get()
    client = client_for(officer)

    response = client.post(reverse("notifications:read", args=[notice.pk]))

    assert response.json()["is_read"] is True
    assert client.get(LIST_URL).json()["unread"] == 0


def test_someone_elses_notice_cannot_be_touched(client_for, officer, admin_user):
    services.node_silent("R-03")
    admins_notice = Notification.objects.get(recipient=admin_user)

    response = client_for(officer).post(reverse("notifications:read", args=[admins_notice.pk]))

    assert response.status_code == 404
    admins_notice.refresh_from_db()
    assert admins_notice.read_at is None


def test_mark_all_read(client_for, officer):
    services.lake_flagged("L-001", "watch")
    services.node_silent("R-03")
    client = client_for(officer)

    assert client.post(reverse("notifications:read-all")).json() == {"marked_read": 2}
    assert client.get(LIST_URL).json()["unread"] == 0


def test_community_members_have_no_dashboard_notices(client_for, community_user):
    assert client_for(community_user).get(LIST_URL).status_code == 403


def test_signing_in_is_required(api_client):
    assert api_client.get(LIST_URL).status_code == 401


# ---------- it opens the item it is about ----------


def test_lake_notice_opens_the_lake(client_for, officer):
    services.lake_flagged("L-001", "watch")
    link = client_for(officer).get(LIST_URL).json()["results"][0]["link"]

    assert link == "/lakes/L-001"
    lake = client_for(officer).get(reverse("monitoring:lake", args=["L-001"])).json()
    assert lake["name"] == "Badswat upper lake"
    assert lake["is_sample"] is True


def test_node_notice_opens_the_node(client_for, officer):
    services.node_silent("R-03")
    link = client_for(officer).get(LIST_URL).json()["results"][0]["link"]

    assert link == "/network/R-03"
    node = client_for(officer).get(reverse("monitoring:node", args=["R-03"])).json()
    assert node["name"] == "Ishkoman ridge relay"
    assert node["silent_periods"][0]["start"].startswith("2026-12-09")


def test_unknown_item_is_not_found(client_for, officer):
    client = client_for(officer)

    assert client.get(reverse("monitoring:lake", args=["L-999"])).status_code == 404
    assert client.get(reverse("monitoring:node", args=["X-00"])).status_code == 404


# ---------- when a node counts as silent ----------


def test_node_is_silent_after_the_set_number_of_missed_reports():
    node = {"last_report": timezone.now() - timedelta(minutes=46)}

    assert monitoring.node_is_silent(node, report_minutes=15, missed_reports=3) is True
    assert monitoring.node_is_silent(node, report_minutes=15, missed_reports=4) is False


# ---------- the test command ----------


def test_command_raises_a_lake_event(everyone, capsys):
    call_command("make_test_notice", "lake", "L-004", "--level", "warning")

    assert "Sent 3 notification(s)." in capsys.readouterr().out
    assert Notification.objects.filter(title__contains="moved to Warning").count() == 3


def test_command_raises_a_node_event(everyone):
    call_command("make_test_notice", "node")

    assert Notification.objects.filter(kind="node").count() == 2


def test_command_reports_an_unknown_item(everyone):
    with pytest.raises(CommandError, match="Unknown lake L-999"):
        call_command("make_test_notice", "lake", "L-999")
