"""The reports on the Reports page (DR-03, Figma W20).

Each report is a title, its columns and a function that returns the rows for one valley and
date range. Time-stamped data (lake passes, alerts, silent periods) is limited to the range;
plans (evacuation, assembly points, exposure) are the current plan for the valley.
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, time

from django.utils import timezone

from apps.monitoring import services as monitoring


@dataclass(frozen=True)
class Report:
    key: str
    title: str
    description: str
    columns: tuple  # (heading, row key) pairs
    rows: Callable  # (valley_name, start, end) -> list of dicts
    uses_dates: bool = True


def _lake_rows(valley, start, end):
    """The last result of every lake inside the period. Level and rank have no history, so the
    report calls them "now"."""
    return [
        {**lake, "level": lake["level"].title(), "last_pass": lake["last_pass"].isoformat()}
        for lake in monitoring.lakes_in_period(valley, start, end)
    ]


def _alert_rows(valley, start, end):
    rows = []
    for alert in monitoring.alerts(valley, start, end):
        sent = timezone.localtime(alert["sent_at"]).strftime("%Y-%m-%d %H:%M")
        for village in alert["delivery"]:
            rows.append(
                {
                    "code": alert["code"],
                    "sent": sent,
                    "level": alert["level"].title(),
                    "village": village["village"],
                    "lora": f"{village['lora']}%",
                    "app": f"{village['app']}%",
                    "cell": f"{village['cell']}%",
                }
            )
    return rows


def _overlap_minutes(period, start, end):
    """Minutes of a silent period that fall inside the chosen days."""
    begin, finish = period
    first = timezone.make_aware(datetime.combine(start, time.min))
    last = timezone.make_aware(datetime.combine(end, time.max))
    seconds = (min(finish, last) - max(begin, first)).total_seconds()
    return max(0, round(seconds / 60))


def _network_rows(valley, start, end):
    rows = []
    for node in monitoring.nodes(valley):
        silent = [p for p in node["silent_periods"] if _overlap_minutes(p, start, end) > 0]
        rows.append(
            {
                "code": node["code"],
                "name": node["name"],
                "kind": node["kind"].title(),
                "uptime": f"{node['uptime_percent']}%",
                "battery": f"{node['battery_percent']}%",
                "silent_periods": len(silent),
                "silent_minutes": sum(_overlap_minutes(p, start, end) for p in silent),
            }
        )
    return rows


def _evacuation_rows(valley, start, end):
    return monitoring.evacuation(valley)


def _assembly_rows(valley, start, end):
    return [
        {**point, "status": point["status"].title()} for point in monitoring.assembly_points(valley)
    ]


def _exposure_rows(valley, start, end):
    return monitoring.exposure(valley)


REPORTS = {
    report.key: report
    for report in (
        Report(
            "lake-status",
            "Lake status report",
            "The last area of each lake in the period, with its level and hazard rank now",
            (
                ("Lake", "code"),
                ("Name", "name"),
                ("Level now", "level"),
                ("Area (ha)", "area_ha"),
                ("Change vs past max (%)", "area_change_percent"),
                ("Hazard rank now", "hazard_rank"),
                ("Last satellite pass", "last_pass"),
            ),
            _lake_rows,
        ),
        Report(
            "evacuation-plan",
            "Evacuation plan per village",
            "Time margins, routes and assembly points",
            (
                ("Village", "village"),
                ("Households", "households"),
                ("Time margin (min)", "time_margin_min"),
                ("Route", "route"),
                ("Assembly point", "assembly_point"),
            ),
            _evacuation_rows,
            uses_dates=False,
        ),
        Report(
            "assembly-points",
            "Assembly point proposal",
            "Existing and proposed points with households served",
            (
                ("Assembly point", "name"),
                ("Status", "status"),
                ("Capacity (people)", "capacity"),
                ("Households served", "households_served"),
            ),
            _assembly_rows,
            uses_dates=False,
        ),
        Report(
            "alert-delivery",
            "Alert delivery report",
            "Delivery per channel and village for each alert",
            (
                ("Alert", "code"),
                ("Sent", "sent"),
                ("Level", "level"),
                ("Village", "village"),
                ("LoRa", "lora"),
                ("App", "app"),
                ("Cell broadcast", "cell"),
            ),
            _alert_rows,
        ),
        Report(
            "network-health",
            "Network health report",
            "Node uptime, battery and silent periods",
            (
                ("Node", "code"),
                ("Name", "name"),
                ("Type", "kind"),
                ("Uptime", "uptime"),
                ("Battery", "battery"),
                ("Silent periods", "silent_periods"),
                ("Silent (min)", "silent_minutes"),
            ),
            _network_rows,
        ),
        Report(
            "exposure-summary",
            "Exposure summary",
            "People, buildings and services in each scenario",
            (
                ("Lake", "lake"),
                ("Scenario", "scenario"),
                ("People", "people"),
                ("Buildings", "buildings"),
                ("Services", "services"),
            ),
            _exposure_rows,
            uses_dates=False,
        ),
    )
}
