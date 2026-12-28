"""Push alerts (CA-03) and the All clear (CA-07) to the phones of a village.

`send_alert` and `send_all_clear` are the functions to call when an officer sends or closes an
alert (Alert epic, AL-01 to AL-09); until then only the command `send_test_push` calls them.

Sending is switched off until FIREBASE_CREDENTIALS is set: messages are built and counted, but
nothing leaves the server. The switch "Mobile app" on the Settings page also stops it.
"""

import logging
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from enum import StrEnum

from django.conf import settings

from apps.places.models import Village
from apps.system_settings.services import load_settings

from .alerts import ALL_CLEAR, LEVEL_NAMES, WHAT_TO_DO
from .evacuation import village_route
from .models import PushDevice

logger = logging.getLogger(__name__)
SENT_AT_ONCE = 16


class Result(StrEnum):
    SENT = "sent"
    FAILED = "failed"
    GONE = "removed"  # the app was deleted from the phone
    OFF = "not sent (push is switched off)"


class Sender:
    def send(self, token, data):
        """Send the data to one phone and return a `Result`."""
        raise NotImplementedError


class SwitchedOffSender(Sender):
    def send(self, token, data):
        return Result.OFF


def get_sender():
    if not settings.FIREBASE_CREDENTIALS:
        return SwitchedOffSender()
    from .firebase import FirebaseSender

    return FirebaseSender(settings.FIREBASE_CREDENTIALS)


def alert_data(alert, village, is_test=False):
    """What the full-screen alert shows. Firebase accepts only texts as values."""
    evacuation = village_route(village)
    safe_point, route = evacuation["safe_point"], evacuation["route"]
    return {
        "type": "alert",
        "alert": alert["code"],
        "level": alert["level"],
        "level_name": LEVEL_NAMES[alert["level"]],
        "message": alert["message"],
        "sent_at": alert["sent_at"].isoformat(),
        "village_id": str(village.pk),
        "village": village.name,
        "safe_point": safe_point["name"] if safe_point else "",
        "walking_minutes": str(route["walking_minutes"]) if route else "",
        "advice": evacuation["text"],
        "is_test": "true" if is_test else "false",
    }


def _send_to_village(sender, village, data):
    """Send to every phone of the village; phones that Firebase no longer knows are removed."""
    tokens = list(PushDevice.objects.filter(village=village).values_list("token", flat=True))
    with ThreadPoolExecutor(max_workers=SENT_AT_ONCE) as pool:
        results = list(pool.map(lambda token: sender.send(token, data), tokens))
    gone = [token for token, result in zip(tokens, results, strict=True) if result == Result.GONE]
    PushDevice.objects.filter(token__in=gone).delete()
    return Counter(str(result) for result in results)


def send_to_villages(alert, make_data):
    """{village name: how many phones had which result} for every village of the alert."""
    if not load_settings().app_enabled:
        logger.info("Alert %s: the mobile app channel is off in Settings", alert["code"])
        return {}
    sender = get_sender()
    names = [row["village"] for row in alert["delivery"]]
    villages = Village.objects.select_related("valley").filter(
        valley__name=alert["valley"], name__in=names
    )
    results = {
        village.name: _send_to_village(sender, village, make_data(village)) for village in villages
    }
    logger.info("Alert %s, push: %s", alert["code"], results)
    return results


def send_alert(alert, is_test=False):
    return send_to_villages(alert, lambda village: alert_data(alert, village, is_test))


def all_clear_data(alert, village, is_test=False):
    """The All clear replaces the alert on the phone. It wakes nobody with a full-screen alert."""
    return {
        "type": ALL_CLEAR,
        "alert": alert["code"],
        "level": ALL_CLEAR,
        "level_name": LEVEL_NAMES[ALL_CLEAR],
        "message": alert["all_clear_message"],
        "sent_at": alert["closed_at"].isoformat(),
        "village_id": str(village.pk),
        "village": village.name,
        "advice": WHAT_TO_DO[ALL_CLEAR],
        "is_test": "true" if is_test else "false",
    }


def send_all_clear(alert, is_test=False):
    return send_to_villages(alert, lambda village: all_clear_data(alert, village, is_test))
