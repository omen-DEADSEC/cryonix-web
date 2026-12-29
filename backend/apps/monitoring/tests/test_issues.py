"""DR-04 (FC-23): the officers hear once about a silent node, and about an active alert that is
higher than its lake."""

import pytest
from django.core.management import call_command

from apps.lakes.models import Lake
from apps.monitoring import sample_data
from apps.monitoring.issues import check_alerts, check_nodes
from apps.monitoring.models import OpenIssue
from apps.notifications.models import Notification

pytestmark = pytest.mark.django_db


def set_node(monkeypatch, code, minutes):
    rows = [
        {**node, "reported_minutes_ago": minutes} if node["code"] == code else node
        for node in sample_data.NODES
    ]
    monkeypatch.setattr(sample_data, "NODES", rows)


def titles(user):
    return list(user.notifications.values_list("title", flat=True))


def test_a_silent_node_is_told_once(officer, staff_user):
    assert check_nodes() == ["R-03"]
    assert check_nodes() == []

    assert officer.notifications.filter(kind="node").count() == 1
    assert "R-03" in officer.notifications.get().title
    assert titles(staff_user) == []


def test_the_next_silent_period_is_told_again(officer, monkeypatch):
    silent = sample_data.NODES
    check_nodes()
    set_node(monkeypatch, "R-03", 1)
    assert check_nodes() == []
    assert OpenIssue.objects.get().ended_at is not None

    monkeypatch.setattr(sample_data, "NODES", silent)

    assert check_nodes() == ["R-03"]
    assert len(titles(officer)) == 2


def test_a_valley_that_is_switched_off_tells_nothing(officer, ghizer):
    ghizer.is_pilot = False
    ghizer.save()

    assert check_nodes() == []


def test_an_alert_higher_than_its_lake_is_told_once(officer, staff_user):
    assert check_alerts() == []
    Lake.objects.filter(code="L-001").update(level="advisory")

    assert check_alerts() == ["A-0012"]
    assert check_alerts() == []

    notice = officer.notifications.get()
    assert (notice.title, notice.link) == ("Alert A-0012 is higher than its lake", "/alerts")
    assert "the alert says Watch" in notice.body and "now at Advisory" in notice.body
    assert titles(staff_user) == []


def test_the_alerts_page_marks_it(client_for, officer, ghizer):
    Lake.objects.filter(code="L-001").update(level="advisory")

    rows = client_for(officer).get("/api/monitoring/alerts/", {"valley": ghizer.pk}).json()

    marked = {row["code"]: row["is_above_its_lake"] for row in rows["results"]}
    assert marked["A-0012"] is True
    assert sum(marked.values()) == 1


def test_the_hourly_job_does_everything(officer, capsys, settings):
    settings.WEATHER_SOURCE = "apps.lakes.sample_heat_wave"
    Lake.objects.filter(code="L-001").update(level="advisory")

    call_command("hourly_job")

    printed = capsys.readouterr().out
    assert "Node R-03 is silent" in printed
    assert Notification.objects.filter(kind="node").exists()


def test_the_nodes_are_checked_when_the_images_break(officer, monkeypatch):
    def broken(*args, **options):
        raise RuntimeError("disk full")

    monkeypatch.setattr("apps.core.management.commands.hourly_job.call_command", broken)
    Lake.objects.filter(code="L-001").update(level="advisory")

    with pytest.raises(RuntimeError, match="disk full"):
        call_command("hourly_job")

    assert OpenIssue.objects.count() == 2  # the silent node and the alert
