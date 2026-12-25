"""Who gets a notification, and how it reaches them (DR-04).

Every notice appears in the dashboard (bell and Profile page). It is also emailed to users who
have an email address and have not switched notification emails off.
"""

from django.conf import settings
from django.db import transaction
from django.db.models import Q

from apps.accounts.models import Role, User
from apps.core.mail import deliver
from apps.monitoring import services as monitoring
from apps.system_settings.services import load_settings

from .models import Notification

# Who is told about what. Organisation staff hear about lakes (shelter planning); network
# faults go to the people who act on them.
RECIPIENT_ROLES = {
    Notification.Kind.LAKE: (Role.ADMIN, Role.OFFICER, Role.STAFF),
    Notification.Kind.NODE: (Role.ADMIN, Role.OFFICER),
}

# AC-11: the switch on the user's profile for each notification type
CHOICE_FIELDS = {
    Notification.Kind.LAKE: "lake_notifications",
    Notification.Kind.NODE: "node_notifications",
}

LEVEL_NAMES = {"advisory": "Advisory", "watch": "Watch", "warning": "Warning"}


def kinds_for_role(role):
    """Notification types a role can receive, for the switches on the profile page (AC-11)."""
    return [kind for kind, roles in RECIPIENT_ROLES.items() if role in roles]


def recipients_for(kind, valley_name=None, roles=None):
    """Active users whose role hears about `kind` and who have not switched that type off
    (AC-11). Organisation staff only hear about the valleys of their organisation (AC-08).
    `roles` limits a notice to fewer roles than usual."""
    users = User.objects.filter(
        is_active=True, role__in=roles or RECIPIENT_ROLES[kind], **{CHOICE_FIELDS[kind]: True}
    )
    if valley_name is None:
        return users
    return users.filter(~Q(role=Role.STAFF) | Q(organisation__valleys__name=valley_name)).distinct()


@transaction.atomic
def notify(kind, title, body, link, valley_name=None, roles=None):
    """Create one notification per recipient and email those who want emails."""
    notices = []
    for user in recipients_for(kind, valley_name, roles):
        notice = Notification.objects.create(
            recipient=user, kind=kind, title=title, body=body, link=link
        )
        if user.email and user.email_notifications:
            transaction.on_commit(lambda notice=notice: _email(notice))
        notices.append(notice)
    return notices


def _email(notice):
    url = f"{settings.FRONTEND_URL}{notice.link}"
    sent = deliver(
        subject=f"Cryonix: {notice.title}",
        message=(
            f"{notice.title}\n{notice.body}\n\nOpen it in Cryonix: {url}\n\n"
            "You get this email because notification emails are on in your Cryonix profile."
        ),
        recipients=[notice.recipient.email],
    )
    if sent:
        Notification.objects.filter(pk=notice.pk).update(emailed=True)


# ---------- Events ----------


def lake_waits_for_review(lake, reason):
    """LM-06: a new flag in the review queue. Only the roles that may review it are told; the
    level has not changed, so organisation staff hear nothing yet."""
    return notify(
        Notification.Kind.LAKE,
        f"{lake.code} {lake.name} waits for review",
        f"{lake.valley.name} valley · {reason}",
        f"/lakes/{lake.code}",
        lake.valley.name,
        roles=(Role.ADMIN, Role.OFFICER),
    )


def lake_level_changed(lake, why):
    """LM-07 and LM-08: the level is different now."""
    return notify(
        Notification.Kind.LAKE,
        f"{lake.code} {lake.name} is now at {lake.get_level_display()}",
        f"{lake.valley.name} valley · {why}",
        f"/lakes/{lake.code}",
        lake.valley.name,
    )


# The next two are raised by the make_test_notice command. A silent node is raised by the
# LoRa stories later.


def lake_flagged(lake_code, level):
    lake = monitoring.get_lake(lake_code)
    if lake is None:
        raise ValueError(f"Unknown lake {lake_code}")
    if level not in LEVEL_NAMES:
        raise ValueError(f"Unknown level {level}")
    title = f"{lake['code']} {lake['name']} moved to {LEVEL_NAMES[level]}"
    body = (
        f"{lake['valley']} valley · area {lake['area_change_percent']:+.1f}% "
        "against its past maximum · review it now"
    )
    return notify(Notification.Kind.LAKE, title, body, f"/lakes/{lake['code']}", lake["valley"])


def node_silent(node_code):
    node = monitoring.get_node(node_code)
    if node is None:
        raise ValueError(f"Unknown node {node_code}")
    settings_row = load_settings()
    title = f"{node['code']} {node['name']} is silent"
    body = (
        f"{node['valley']} valley · no report for {settings_row.node_silent_after_missed} "
        f"reports in a row · battery {node['battery_percent']}% · maintenance task suggested"
    )
    return notify(Notification.Kind.NODE, title, body, f"/network/{node['code']}", node["valley"])
