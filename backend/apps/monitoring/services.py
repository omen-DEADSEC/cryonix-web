"""Read access to lakes, nodes, alerts, exposure and evacuation plans.

Lakes come from the database since Sprint 2 (apps/lakes). The rest still comes from
`sample_data` (invented values); later sprints replace the bodies of these functions with
queries on the real models, and callers stay the same.
"""

from collections import Counter
from datetime import timedelta

from django.utils import timezone

from apps.lakes.services import lake_rows, last_results

from . import sample_data

IS_SAMPLE = True  # shown as "Sample data" on the dashboard and in every report

CHANNELS = ("lora", "app", "cell")


def _in_valley(rows, valley_name):
    return [row for row in rows if row["valley"] == valley_name]


def lakes(valley_name):
    return lake_rows(valley__name=valley_name)


def lakes_in_period(valley_name, start, end):
    return last_results(valley_name, start, end)


def get_lake(code):
    return next(iter(lake_rows(code=code)), None)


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


def _is_above_its_lake(alert, lake):
    """An active alert says more than the level of its lake."""
    levels = sample_data.LEVELS
    return (
        alert["status"] == "active"
        and lake is not None
        and levels.index(alert["level"]) > levels.index(lake["level"])
    )


def all_alerts(valley_name):
    """Every alert of the valley, newest first, with its average delivery (W14)."""
    rows = sorted(_in_valley(sample_data.ALERTS, valley_name), key=lambda a: a["sent_at"])
    return [{**alert, "delivered_percent": delivered_percent(alert)} for alert in rows[::-1]]


def alerts_with_lakes(valley_name):
    """The alerts with the present level of their lake, for the Alerts page."""
    lake_of = {lake["code"]: lake for lake in lakes(valley_name)}
    return [
        {
            **alert,
            "lake_level": lake_of[alert["lake"]]["level"] if alert["lake"] in lake_of else None,
            "is_above_its_lake": _is_above_its_lake(alert, lake_of.get(alert["lake"])),
        }
        for alert in all_alerts(valley_name)
    ]


def alerts_above_their_lake(valley_name):
    """[(alert, its lake)] for active alerts whose lake went down."""
    lake_of = {lake["code"]: lake for lake in lakes(valley_name)}
    return [
        (alert, lake_of[alert["lake"]])
        for alert in all_alerts(valley_name)
        if _is_above_its_lake(alert, lake_of.get(alert["lake"]))
    ]


def get_alert(code):
    return next((alert for alert in sample_data.ALERTS if alert["code"] == code), None)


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
    """The assembly points with the capacity of their shelter and the households of the plans
    that lead there, so that every page and report shows the same numbers."""
    capacity = {shelter["name"]: shelter["capacity"] for shelter in shelter_rows(valley_name)}
    households = Counter()
    for plan in evacuation(valley_name):
        households[plan["assembly_point"]] += plan["households"]
    return [
        {
            **point,
            "capacity": capacity[point["name"]],
            "households_served": households[point["name"]],
        }
        for point in _in_valley(sample_data.ASSEMBLY_POINTS, valley_name)
    ]


def shelter_status(shelter, filling_percent):
    """Open, filling (at or above the Settings threshold) or full."""
    if shelter["inside_now"] >= shelter["capacity"]:
        return "full"
    if shelter["inside_now"] * 100 >= shelter["capacity"] * filling_percent:
        return "filling"
    return "open"


def shelter_rows(valley_name):
    """The shelters as they are stored, without their status."""
    return _in_valley(sample_data.SHELTERS, valley_name)


def shelters(valley_name, filling_percent):
    return [
        {
            **shelter,
            "free": max(shelter["capacity"] - shelter["inside_now"], 0),
            "status": shelter_status(shelter, filling_percent),
        }
        for shelter in shelter_rows(valley_name)
    ]
