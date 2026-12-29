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
    Notification.Kind.ACCOUNT: (Role.ADMIN,),
}
REVIEWERS = (Role.ADMIN, Role.OFFICER)

# AC-11: the switch on the user's profile for each notification type. Account requests have
# none: they are part of an administrator's work.
CHOICE_FIELDS = {
    Notification.Kind.LAKE: "lake_notifications",
    Notification.Kind.NODE: "node_notifications",
}

LEVEL_NAMES = {"advisory": "Advisory", "watch": "Watch", "warning": "Warning"}


def kinds_for_role(role):
    """Notification types with a switch on the profile page, for this role (AC-11)."""
    return [kind for kind in CHOICE_FIELDS if role in RECIPIENT_ROLES[kind]]


def recipients_for(kind, valley_name=None, roles=None):
    """Active users whose role hears about `kind` and who have not switched that type off
    (AC-11). Organisation staff only hear about the valleys of their organisation (AC-08).
    `roles` limits a notice to fewer roles than usual."""
    users = User.objects.filter(is_active=True, role__in=roles or RECIPIENT_ROLES[kind])
    if kind in CHOICE_FIELDS:
        users = users.filter(**{CHOICE_FIELDS[kind]: True})
    if valley_name is None:
        return users
    return users.filter(~Q(role=Role.STAFF) | Q(organisation__valleys__name=valley_name)).distinct()


@transaction.atomic
def notify(kind, title, body, link, valley_name=None, roles=None, by_email=True):
    """Create one notification per recipient and email those who want emails."""
    notices = []
    for user in recipients_for(kind, valley_name, roles):
        notice = Notification.objects.create(
            recipient=user, kind=kind, title=title, body=body, link=link
        )
        if by_email and user.email and user.email_notifications:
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
        roles=REVIEWERS,
    )


def new_lakes_found(valley, lakes):
    """LM-02: water where no lake was known. One notice for one image, however many lakes."""
    codes = ", ".join(lake.code for lake in lakes[:10]) + (", …" if len(lakes) > 10 else "")
    one = len(lakes) == 1
    return notify(
        Notification.Kind.LAKE,
        f"New lake found: {codes}" if one else f"{len(lakes)} new lakes found",
        f"{valley.name} valley · {codes} · not named yet, dam type not known",
        f"/lakes/{lakes[0].code}" if one else "/lakes",
        valley.name,
        roles=REVIEWERS,
    )


def alert_above_its_lake(alert, lake):
    """The lake went down, but the alert for its villages is still active. The officer decides;
    the villages keep seeing the alert (decided by Abdullah, 29 Dec 2026)."""
    return notify(
        Notification.Kind.LAKE,
        f"Alert {alert['code']} is higher than its lake",
        f"{alert['valley']} valley · the alert says {LEVEL_NAMES[alert['level']]}, but "
        f"{lake['code']} {lake['name']} is now at {lake['level'].title()}. Check the alert.",
        "/alerts",
        alert["valley"],
        roles=REVIEWERS,
    )


def account_request_waits(account_request):
    """AC-02: shown in the bell. The email with the details is sent by apps/accounts."""
    return notify(
        Notification.Kind.ACCOUNT,
        f"{account_request.full_name} asks for an account",
        f"{account_request.organisation} · {account_request.email}"[:300],
        "/users",
        by_email=False,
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


def lake_flag_confirmed(lake, reasons):
    """LM-07: an officer confirmed a danger, and the level was high enough already."""
    return notify(
        Notification.Kind.LAKE,
        f"{lake.code} {lake.name}: {reasons}"[:200],
        f"{lake.valley.name} valley · Confirmed by an officer. The level stays at "
        f"{lake.get_level_display()}.",
        f"/lakes/{lake.code}",
        lake.valley.name,
    )


def lake_flagged(lake_code, level):
    """Only for the make_test_notice command."""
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
    """DR-04: raised once for every silent period (apps/monitoring/issues.py)."""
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
