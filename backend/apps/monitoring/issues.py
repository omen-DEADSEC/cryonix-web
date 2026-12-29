"""Checks of the hourly job that tell the officers once: silent nodes (DR-04), and alerts that
are higher than their lake."""

from django.db import transaction
from django.utils import timezone

from apps.notifications.services import alert_above_its_lake, node_silent
from apps.places.models import Valley
from apps.system_settings.services import load_settings

from . import services
from .models import OpenIssue


@transaction.atomic
def _update(kind, problems, now):
    """`problems`: {code: function that tells about it}. Tells about the new ones, closes the
    ones that are over, and returns the codes of the new ones."""
    opened = OpenIssue.objects.select_for_update().filter(kind=kind, ended_at=None)
    known = set(opened.values_list("code", flat=True))
    opened.exclude(code__in=problems).update(ended_at=now)
    new = [code for code in problems if code not in known]
    for code in new:
        OpenIssue.objects.create(kind=kind, code=code, since=now)
        problems[code]()
    return new


def _active_valley_names():
    return list(Valley.objects.filter(is_pilot=True).values_list("name", flat=True))


def check_nodes(now=None):
    """One notification for every silent period of a node. Returns the newly silent nodes."""
    now = now or timezone.now()
    limits = load_settings()
    silent = [
        node["code"]
        for valley in _active_valley_names()
        for node in services.nodes(valley)
        if services.node_is_silent(
            node, limits.node_report_minutes, limits.node_silent_after_missed, now
        )
    ]
    return _update(
        OpenIssue.Kind.NODE, {code: lambda code=code: node_silent(code) for code in silent}, now
    )


def check_alerts(now=None):
    """One notification when an active alert is higher than its lake. Returns their codes."""
    problems = {
        alert["code"]: lambda alert=alert, lake=lake: alert_above_its_lake(alert, lake)
        for valley in _active_valley_names()
        for alert, lake in services.alerts_above_their_lake(valley)
    }
    return _update(OpenIssue.Kind.ALERT, problems, now or timezone.now())
