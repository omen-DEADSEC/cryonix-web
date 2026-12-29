"""The alert level of a village (CA-02), the All clear (CA-07) and the past alerts (CA-10).

Decided by Abdullah, 26 Dec 2026: a villager sees only alerts that an officer sent. A lake that
is flagged or goes to Watch by itself changes nothing on the home screen. When the alert is
closed, its All clear takes its place for three days, or until a new alert is sent.
"""

from datetime import timedelta

from django.utils import timezone

from apps.monitoring import services
from apps.monitoring.sample_data import LEVELS

NO_ALERT = "none"
ALL_CLEAR = "all_clear"
ALL_CLEAR_SHOWN = timedelta(days=3)  # decided by Abdullah, 29 Dec 2026; the history keeps it
LEVEL_NAMES = {
    NO_ALERT: "No alert",
    "advisory": "Advisory",
    "watch": "Watch",
    "warning": "Warning",
    ALL_CLEAR: "All clear",
}
NO_ALERT_MESSAGE = "There is no alert for your village."
# One short line for the home screen, for each level
WHAT_TO_DO = {
    NO_ALERT: "Know your safe point and the path to it.",
    "advisory": "Stay away from the river and keep your phone charged.",
    "watch": "Get ready to leave. Help older people and children to get ready.",
    "warning": "Go to your safe point now. Do not cross the river.",
    ALL_CLEAR: "Return only when local officials say so.",
}


def village_alerts(village):
    """Every alert that was sent to the village, newest first."""
    return [
        alert
        for alert in services.all_alerts(village.valley.name)
        if any(row["village"] == village.name for row in alert["delivery"])
    ]


def _sent_message(alert):
    return {
        "level": alert["level"],
        "message": alert["message"],
        "alert": alert["code"],
        "sent_at": alert["sent_at"],
    }


def _all_clear_message(alert):
    return {
        "level": ALL_CLEAR,
        "message": alert["all_clear_message"],
        "alert": alert["code"],
        "sent_at": alert["closed_at"],
    }


def _shown_message(village):
    """The highest active alert (the newest of the same level), so that a lower alert for
    another lake never hides a Warning. Without one, the All clear of the last alert for a few
    days."""
    alerts = village_alerts(village)
    active = [alert for alert in alerts if alert["status"] == "active"]
    if active:
        return _sent_message(max(active, key=lambda alert: LEVELS.index(alert["level"])))
    closed = max(alerts, key=lambda alert: alert["closed_at"], default=None)
    if closed and timezone.now() - closed["closed_at"] < ALL_CLEAR_SHOWN:
        return _all_clear_message(closed)
    return {"level": NO_ALERT, "message": NO_ALERT_MESSAGE, "alert": None, "sent_at": None}


def _with_texts(message):
    level = message["level"]
    return {**message, "level_name": LEVEL_NAMES[level], "what_to_do": WHAT_TO_DO[level]}


def village_status(village):
    return {
        **_with_texts(_shown_message(village)),
        "updated_at": timezone.now(),
        "is_sample": services.IS_SAMPLE,
    }


def alert_history(village):
    """Every message the village received, newest first (CA-10): the alerts, and the All clear
    of each closed one (CA-07)."""
    names = {lake["code"]: lake["name"] for lake in services.lakes(village.valley.name)}
    rows = []
    for alert in village_alerts(village):
        messages = [_sent_message(alert)]
        if alert["status"] == "closed":
            messages.append(_all_clear_message(alert))
        place = {"valley": village.valley.name, "lake": names.get(alert["lake"], alert["lake"])}
        rows += [{**_with_texts(message), **place} for message in messages]
    return sorted(rows, key=lambda row: row["sent_at"], reverse=True)
