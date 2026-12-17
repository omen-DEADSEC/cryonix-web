"""Read access to lakes, nodes, alerts, exposure and evacuation plans.

Sprint 1: everything comes from `sample_data` (invented values). Later sprints replace the
bodies of these functions with queries on the real models; callers stay the same.
"""

from datetime import timedelta

from django.utils import timezone

from . import sample_data

IS_SAMPLE = True  # shown as "Sample data" on the dashboard and in every report

CHANNELS = ("lora", "app", "cell")


def _in_valley(rows, valley_name):
    return [row for row in rows if row["valley"] == valley_name]


def lakes(valley_name):
    rows = _in_valley(sample_data.LAKES, valley_name)
    return [
        {**lake, "area_change_percent": round((lake["area_ha"] / lake["past_max_ha"] - 1) * 100, 1)}
        for lake in rows
    ]


def get_lake(code):
    lake = next((item for item in sample_data.LAKES if item["code"] == code), None)
    if lake is None:
        return None
    return next(item for item in lakes(lake["valley"]) if item["code"] == code)


def _with_report_time(node, now=None):
    now = now or timezone.now()
    row = {key: value for key, value in node.items() if key != "reported_minutes_ago"}
    row["last_report"] = now - timedelta(minutes=node["reported_minutes_ago"])
    return row


def nodes(valley_name):
    return [_with_report_time(node) for node in _in_valley(sample_data.NODES, valley_name)]


def get_node(code):
    node = next((node for node in sample_data.NODES if node["code"] == code), None)
    return None if node is None else _with_report_time(node)


def node_is_silent(node, report_minutes, missed_reports, now=None):
    """A node is silent once it has missed `missed_reports` reports in a row."""
    now = now or timezone.now()
    return now - node["last_report"] > timedelta(minutes=report_minutes * missed_reports)


def all_alerts(valley_name):
    """Every alert of the valley, newest first, with its average delivery (W14)."""
    rows = sorted(_in_valley(sample_data.ALERTS, valley_name), key=lambda a: a["sent_at"])
    return [{**alert, "delivered_percent": delivered_percent(alert)} for alert in rows[::-1]]


def channel_delivery(alert):
    """Average share of people reached on each channel over the alert's villages."""
    villages = alert["delivery"]
    return {
        channel: round(sum(row[channel] for row in villages) / len(villages))
        for channel in CHANNELS
    }


def delivered_percent(alert):
    per_channel = channel_delivery(alert)
    return round(sum(per_channel.values()) / len(per_channel))


def alerts(valley_name, start, end):
    return [
        alert
        for alert in _in_valley(sample_data.ALERTS, valley_name)
        if start <= timezone.localdate(alert["sent_at"]) <= end
    ]


def exposure(valley_name):
    return _in_valley(sample_data.EXPOSURE, valley_name)


def evacuation(valley_name):
    return _in_valley(sample_data.EVACUATION, valley_name)


def assembly_points(valley_name):
    return _in_valley(sample_data.ASSEMBLY_POINTS, valley_name)


def shelter_status(shelter, filling_percent):
    """Open, filling (at or above the Settings threshold) or full."""
    if shelter["inside_now"] >= shelter["capacity"]:
        return "full"
    if shelter["inside_now"] * 100 >= shelter["capacity"] * filling_percent:
        return "filling"
    return "open"


def shelters(valley_name, filling_percent):
    return [
        {
            **shelter,
            "free": max(shelter["capacity"] - shelter["inside_now"], 0),
            "status": shelter_status(shelter, filling_percent),
        }
        for shelter in _in_valley(sample_data.SHELTERS, valley_name)
    ]
