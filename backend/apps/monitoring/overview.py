"""The key numbers of one valley on one screen (DR-01, Figma W03).

Every number here is worked out from `services`, so it changes by itself when the sample data
is replaced by the real models in later sprints.
"""

from apps.lakes.reviews import waiting_for_review

from . import services
from .sample_data import LEVELS

CHANNEL_LABELS = {
    "lora": "LoRa loudspeakers",
    "app": "Mobile app",
    "cell": "Calls and cell broadcast",
}


def _level_rank(lake):
    return LEVELS.index(lake["level"])


def _people_at_risk(valley_name, raised_lakes):
    """People in the largest flood scenario of every lake at Advisory or above."""
    codes = {lake["code"] for lake in raised_lakes}
    largest = {}
    for row in services.exposure(valley_name):
        if row["lake"] in codes:
            largest[row["lake"]] = max(largest.get(row["lake"], 0), row["people"])
    return sum(largest.values())


def _last_delivery(valley_name):
    alerts = services.all_alerts(valley_name)
    if not alerts:
        return None
    alert = alerts[0]
    return {
        "code": alert["code"],
        "level": alert["level"],
        "sent_at": alert["sent_at"],
        "villages": len(alert["delivery"]),
        "channels": [
            {"key": key, "label": CHANNEL_LABELS[key], "percent": percent}
            for key, percent in services.channel_delivery(alert).items()
        ],
    }


def _needs_attention(raised, lakes, waiting):
    """Raised lakes, and lakes at Baseline that wait for an officer's review."""
    calm = [lake for lake in lakes if lake["level"] == "baseline" and lake["code"] in waiting]
    return [
        {
            "code": lake["code"],
            "name": lake["name"],
            "level": lake["level"],
            "reason": f"Area {lake['area_change_percent']:+.1f}% against its past maximum",
            "waits_for_review": waiting.get(lake["code"]),
        }
        for lake in [*raised, *calm]
    ]


def overview(valley_name, settings):
    lakes = services.lakes(valley_name)
    raised = sorted(
        (lake for lake in lakes if lake["level"] != "baseline"),
        key=lambda lake: (-_level_rank(lake), lake["hazard_rank"]),
    )
    shelters = services.shelters(valley_name, settings.shelter_filling_percent)
    nodes = [
        {
            **node,
            "online": not services.node_is_silent(
                node, settings.node_report_minutes, settings.node_silent_after_missed
            ),
        }
        for node in services.nodes(valley_name)
    ]
    active_alerts = [a for a in services.all_alerts(valley_name) if a["status"] == "active"]

    return {
        "valley": valley_name,
        "lakes": {
            "total": len(lakes),
            **{level: sum(lake["level"] == level for lake in lakes) for level in LEVELS},
        },
        "active_alerts": len(active_alerts),
        "people_at_risk": _people_at_risk(valley_name, raised),
        "shelters": {
            "total": len(shelters),
            "open": sum(shelter["status"] != "full" for shelter in shelters),
            "free": sum(shelter["free"] for shelter in shelters),
        },
        "nodes": {
            "total": len(nodes),
            "online": sum(node["online"] for node in nodes),
            "silent": [node["code"] for node in nodes if not node["online"]],
        },
        "needs_attention": _needs_attention(raised, lakes, waiting_for_review(valley_name)),
        "last_delivery": _last_delivery(valley_name),
        "map": {
            "lakes": [
                {k: lake[k] for k in ("code", "name", "level", "lat", "lng")} for lake in lakes
            ],
            "shelters": [
                {k: shelter[k] for k in ("name", "status", "lat", "lng")} for shelter in shelters
            ],
            "nodes": [
                {k: node[k] for k in ("code", "name", "online", "lat", "lng")} for node in nodes
            ],
        },
        "is_sample": services.IS_SAMPLE,
    }
