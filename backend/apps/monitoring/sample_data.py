"""TEMPORARY sample data for Sprint 1.

Lakes, network nodes, alerts, exposure and evacuation plans do not exist yet: they come with
the Lake Monitoring, LoRa, Alert, Exposure and Evacuation epics. Until then the dashboard
stories (DR-03 reports, DR-04 notifications) read these fixed, clearly invented values.

Only `apps.monitoring.services` reads this module. When the real models arrive, change the
functions in services.py to query them; reports, notifications and pages need no change.
All names and numbers here are invented for testing; they are not observations.
"""

from datetime import date, datetime, time

from django.utils import timezone


def _at(day, hour=0, minute=0):
    return timezone.make_aware(datetime.combine(day, time(hour, minute)))


# Lake levels, lowest to highest (the Settings page sets when a lake moves up).
LEVELS = ("baseline", "advisory", "watch", "warning")

LAKES = [
    {
        "code": "L-001",
        "name": "Badswat upper lake",
        "valley": "Ghizer",
        "level": "watch",
        "area_ha": 18.4,
        "past_max_ha": 16.7,
        "hazard_rank": 1,
        "last_pass": date(2026, 12, 12),
    },
    {
        "code": "L-002",
        "name": "Immit moraine lake",
        "valley": "Ghizer",
        "level": "advisory",
        "area_ha": 9.1,
        "past_max_ha": 8.7,
        "hazard_rank": 2,
        "last_pass": date(2026, 12, 12),
    },
    {
        "code": "L-003",
        "name": "Tildas glacier pond",
        "valley": "Ghizer",
        "level": "baseline",
        "area_ha": 4.2,
        "past_max_ha": 4.6,
        "hazard_rank": 3,
        "last_pass": date(2026, 12, 7),
    },
    {
        "code": "L-004",
        "name": "Golen Gol upper lake",
        "valley": "Chitral",
        "level": "warning",
        "area_ha": 12.9,
        "past_max_ha": 10.5,
        "hazard_rank": 1,
        "last_pass": date(2026, 12, 13),
    },
    {
        "code": "L-005",
        "name": "Booni side lake",
        "valley": "Chitral",
        "level": "baseline",
        "area_ha": 3.3,
        "past_max_ha": 3.5,
        "hazard_rank": 2,
        "last_pass": date(2026, 12, 8),
    },
]

NODES = [
    {
        "code": "G-01",
        "name": "Gupis gateway",
        "valley": "Ghizer",
        "kind": "gateway",
        "battery_percent": 96,
        "uptime_percent": 99.6,
        "last_report": _at(date(2026, 12, 16), 6, 45),
        "silent_periods": [],
    },
    {
        "code": "R-03",
        "name": "Ishkoman ridge relay",
        "valley": "Ghizer",
        "kind": "relay",
        "battery_percent": 21,
        "uptime_percent": 92.4,
        "last_report": _at(date(2026, 12, 16), 5, 10),
        "silent_periods": [(_at(date(2026, 12, 9), 2, 0), _at(date(2026, 12, 9), 7, 30))],
    },
    {
        "code": "V-07",
        "name": "Badswat village node",
        "valley": "Ghizer",
        "kind": "village",
        "battery_percent": 74,
        "uptime_percent": 98.9,
        "last_report": _at(date(2026, 12, 16), 6, 40),
        "silent_periods": [],
    },
    {
        "code": "G-02",
        "name": "Booni gateway",
        "valley": "Chitral",
        "kind": "gateway",
        "battery_percent": 88,
        "uptime_percent": 97.8,
        "last_report": _at(date(2026, 12, 16), 6, 44),
        "silent_periods": [(_at(date(2026, 11, 28), 22, 0), _at(date(2026, 11, 29), 1, 15))],
    },
    {
        "code": "V-11",
        "name": "Golen village node",
        "valley": "Chitral",
        "kind": "village",
        "battery_percent": 63,
        "uptime_percent": 95.2,
        "last_report": _at(date(2026, 12, 16), 6, 30),
        "silent_periods": [],
    },
]

# Delivery: share of people reached per channel, per village, for each alert sent.
ALERTS = [
    {
        "code": "A-0012",
        "valley": "Ghizer",
        "level": "watch",
        "sent_at": _at(date(2026, 12, 12), 10, 42),
        "lake": "L-001",
        "delivery": [
            {"village": "Badswat", "lora": 100, "app": 64, "cell": 91},
            {"village": "Immit", "lora": 100, "app": 58, "cell": 88},
            {"village": "Ishkoman", "lora": 96, "app": 71, "cell": 93},
        ],
    },
    {
        "code": "A-0009",
        "valley": "Ghizer",
        "level": "advisory",
        "sent_at": _at(date(2026, 11, 30), 15, 5),
        "lake": "L-002",
        "delivery": [
            {"village": "Immit", "lora": 100, "app": 55, "cell": 86},
        ],
    },
    {
        "code": "A-0011",
        "valley": "Chitral",
        "level": "warning",
        "sent_at": _at(date(2026, 12, 13), 8, 20),
        "lake": "L-004",
        "delivery": [
            {"village": "Golen", "lora": 100, "app": 47, "cell": 0},
            {"village": "Booni", "lora": 92, "app": 68, "cell": 84},
        ],
    },
]

# People, buildings and services inside each flood scenario.
HALF_VOLUME = "50% of lake volume"
FULL_VOLUME = "100% of lake volume"
EXPOSURE = [
    {
        "valley": "Ghizer",
        "lake": "L-001",
        "scenario": HALF_VOLUME,
        "people": 640,
        "buildings": 112,
        "services": "1 school, 1 health post",
    },
    {
        "valley": "Ghizer",
        "lake": "L-001",
        "scenario": FULL_VOLUME,
        "people": 1180,
        "buildings": 205,
        "services": "2 schools, 1 health post, 2 bridges",
    },
    {
        "valley": "Ghizer",
        "lake": "L-002",
        "scenario": FULL_VOLUME,
        "people": 310,
        "buildings": 54,
        "services": "1 bridge",
    },
    {
        "valley": "Chitral",
        "lake": "L-004",
        "scenario": HALF_VOLUME,
        "people": 520,
        "buildings": 96,
        "services": "1 school, 1 power house",
    },
    {
        "valley": "Chitral",
        "lake": "L-004",
        "scenario": FULL_VOLUME,
        "people": 990,
        "buildings": 171,
        "services": "2 schools, 1 power house, 3 bridges",
    },
]

# Time margin = minutes between the household being warned and the water arriving,
# minus the walking time to the assembly point.
EVACUATION = [
    {
        "valley": "Ghizer",
        "village": "Badswat",
        "households": 86,
        "time_margin_min": 14,
        "route": "Upper school path",
        "assembly_point": "Badswat school ground",
    },
    {
        "valley": "Ghizer",
        "village": "Immit",
        "households": 64,
        "time_margin_min": 22,
        "route": "Jamatkhana road",
        "assembly_point": "Immit jamatkhana hill",
    },
    {
        "valley": "Ghizer",
        "village": "Ishkoman",
        "households": 120,
        "time_margin_min": 31,
        "route": "Main road north",
        "assembly_point": "Ishkoman polo ground",
    },
    {
        "valley": "Ghizer",
        "village": "Tildas",
        "households": 65,
        "time_margin_min": 9,
        "route": "Orchard track",
        "assembly_point": "Tildas ridge",
    },
    {
        "valley": "Chitral",
        "village": "Golen",
        "households": 140,
        "time_margin_min": 12,
        "route": "Left-bank footpath",
        "assembly_point": "Golen high school",
    },
    {
        "valley": "Chitral",
        "village": "Booni",
        "households": 210,
        "time_margin_min": 35,
        "route": "Bazaar road",
        "assembly_point": "Booni college ground",
    },
]

ASSEMBLY_POINTS = [
    {
        "valley": "Ghizer",
        "name": "Badswat school ground",
        "status": "existing",
        "capacity": 400,
        "households_served": 86,
    },
    {
        "valley": "Ghizer",
        "name": "Tildas ridge",
        "status": "proposed",
        "capacity": 300,
        "households_served": 65,
    },
    {
        "valley": "Ghizer",
        "name": "Ishkoman polo ground",
        "status": "existing",
        "capacity": 900,
        "households_served": 184,
    },
    {
        "valley": "Chitral",
        "name": "Golen high school",
        "status": "existing",
        "capacity": 600,
        "households_served": 140,
    },
    {
        "valley": "Chitral",
        "name": "Booni college ground",
        "status": "proposed",
        "capacity": 1200,
        "households_served": 210,
    },
]
