"""The alert level of a village (CA-02).

Decided by Abdullah, 26 Dec 2026: a villager sees only alerts that an officer sent. A lake that
is flagged or goes to Watch by itself changes nothing on the home screen.
"""

from django.utils import timezone

from apps.monitoring import services

NO_ALERT = "none"
LEVEL_NAMES = {
    NO_ALERT: "No alert",
    "advisory": "Advisory",
    "watch": "Watch",
    "warning": "Warning",
}
NO_ALERT_MESSAGE = "There is no alert for your village."
# One short line for the home screen, for each level
WHAT_TO_DO = {
    NO_ALERT: "Know your safe point and the path to it.",
    "advisory": "Stay away from the river and keep your phone charged.",
    "watch": "Get ready to leave. Help older people and children to get ready.",
    "warning": "Go to your safe point now. Do not cross the river.",
}


def village_alerts(village):
    """Every alert that was sent to the village, newest first."""
    return [
        alert
        for alert in services.all_alerts(village.valley.name)
        if any(row["village"] == village.name for row in alert["delivery"])
    ]


def _shown_alert(village):
    """The newest alert that is still active."""
    return next((a for a in village_alerts(village) if a["status"] == "active"), None)


def village_status(village):
    alert = _shown_alert(village)
    level = alert["level"] if alert else NO_ALERT
    return {
        "level": level,
        "level_name": LEVEL_NAMES[level],
        "message": alert["message"] if alert else NO_ALERT_MESSAGE,
        "what_to_do": WHAT_TO_DO[level],
        "alert": alert["code"] if alert else None,
        "sent_at": alert["sent_at"] if alert else None,
        "updated_at": timezone.now(),
        "is_sample": services.IS_SAMPLE,
    }
