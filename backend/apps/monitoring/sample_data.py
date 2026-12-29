"""TEMPORARY sample data.

Network nodes, alerts, exposure and evacuation plans do not exist yet: they come with the
LoRa, Alert, Exposure and Evacuation epics (lakes: see apps/lakes). Until then the dashboard
stories (DR-03 reports, DR-04 notifications) read these fixed, clearly invented values.

Map positions (lat, lng) are rough points in the right valley, for the overview map (DR-01);
they are not survey positions.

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

# `reported_minutes_ago`: how long before "now" the node last reported (services turns it
# into a time), so that the overview shows online and silent nodes on any day.
NODES = [
    {
        "code": "G-01",
        "lat": 36.228,
        "lng": 73.443,
        "name": "Gupis gateway",
        "valley": "Ghizer",
        "kind": "gateway",
        "battery_percent": 96,
        "uptime_percent": 99.6,
        "reported_minutes_ago": 2,
        "silent_periods": [],
    },
    {
        "code": "R-03",
        "lat": 36.598,
        "lng": 73.612,
        "name": "Ishkoman ridge relay",
        "valley": "Ghizer",
        "kind": "relay",
        "battery_percent": 21,
        "uptime_percent": 92.4,
        "reported_minutes_ago": 70,
        "silent_periods": [(_at(date(2026, 12, 9), 2, 0), _at(date(2026, 12, 9), 7, 30))],
    },
    {
        "code": "V-07",
        "lat": 36.685,
        "lng": 73.596,
        "name": "Badswat village node",
        "valley": "Ghizer",
        "kind": "village",
        "battery_percent": 74,
        "uptime_percent": 98.9,
        "reported_minutes_ago": 4,
        "silent_periods": [],
    },
    {
        "code": "G-02",
        "lat": 36.277,
        "lng": 72.248,
        "name": "Booni gateway",
        "valley": "Chitral",
        "kind": "gateway",
        "battery_percent": 88,
        "uptime_percent": 97.8,
        "reported_minutes_ago": 3,
        "silent_periods": [(_at(date(2026, 11, 28), 22, 0), _at(date(2026, 11, 29), 1, 15))],
    },
    {
        "code": "V-11",
        "lat": 35.975,
        "lng": 71.883,
        "name": "Golen village node",
        "valley": "Chitral",
        "kind": "village",
        "battery_percent": 63,
        "uptime_percent": 95.2,
        "reported_minutes_ago": 11,
        "silent_periods": [],
    },
]

# `message` is what the villages received, `all_clear_message` what they got at `closed_at`.
# Delivery: share of people reached per channel, per village, for each alert sent.
ALERTS = [
    {
        "code": "A-0012",
        "status": "active",
        "valley": "Ghizer",
        "level": "watch",
        "sent_at": _at(date(2026, 12, 12), 10, 42),
        "message": "Be ready to move. The lake above your village is higher than normal.",
        "lake": "L-001",
        "delivery": [
            {"village": "Badswat", "lora": 100, "app": 64, "cell": 91},
            {"village": "Immit", "lora": 100, "app": 58, "cell": 88},
            {"village": "Ishkoman", "lora": 96, "app": 71, "cell": 93},
        ],
    },
    {
        "code": "A-0009",
        "status": "closed",
        "valley": "Ghizer",
        "level": "advisory",
        "sent_at": _at(date(2026, 11, 30), 15, 5),
        "message": "The lake above your village is larger than before. Stay informed.",
        "closed_at": _at(date(2026, 12, 1), 9, 30),
        "all_clear_message": "The danger has passed. Wait for local guidance before returning.",
        "lake": "L-002",
        "delivery": [
            {"village": "Immit", "lora": 100, "app": 55, "cell": 86},
        ],
    },
    {
        "code": "A-0008",
        "status": "closed",
        "valley": "Ghizer",
        "level": "watch",
        "sent_at": _at(date(2026, 10, 18), 16, 20),
        "message": "Heat wave and lake growth. Be ready to move to your safe point.",
        "closed_at": _at(date(2026, 10, 19), 8, 5),
        "all_clear_message": "The danger has passed. Wait for local guidance before returning.",
        "lake": "L-003",
        "delivery": [
            {"village": "Tildas", "lora": 100, "app": 61, "cell": 90},
            {"village": "Rawshan", "lora": 94, "app": 57, "cell": 87},
        ],
    },
    {
        "code": "A-0011",
        "status": "active",
        "valley": "Chitral",
        "level": "warning",
        "sent_at": _at(date(2026, 12, 13), 8, 20),
        "message": "Move to your safe point now. Follow the marked path. Do not cross the river.",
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
        "valley": "Ghizer",
        "village": "Rawshan",
        "households": 70,
        "time_margin_min": 11,
        "route": "Terrace steps",
        "assembly_point": "Rawshan upper terrace",
    },
    {
        "valley": "Ghizer",
        "village": "Gupis",
        "households": 180,
        "time_margin_min": 40,
        "route": "School lane",
        "assembly_point": "Gupis polo ground",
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

# Capacity comes from the shelter of the same name, households from the plans (services.py).
ASSEMBLY_POINTS = [
    {"valley": "Ghizer", "name": "Badswat school ground", "status": "existing"},
    {"valley": "Ghizer", "name": "Immit jamatkhana hill", "status": "existing"},
    {"valley": "Ghizer", "name": "Ishkoman polo ground", "status": "existing"},
    {"valley": "Ghizer", "name": "Tildas ridge", "status": "existing"},
    {"valley": "Ghizer", "name": "Rawshan upper terrace", "status": "proposed"},
    {"valley": "Ghizer", "name": "Gupis polo ground", "status": "existing"},
    {"valley": "Chitral", "name": "Golen high school", "status": "existing"},
    {"valley": "Chitral", "name": "Booni college ground", "status": "proposed"},
]

# Shelters with a people counter at the door (live occupancy comes with the Shelter epic).
SHELTERS = [
    {
        "valley": "Ghizer",
        "code": "S-01",
        "name": "Badswat school ground",
        "village": "Badswat",
        "facilities": ["Drinking water", "Toilets", "First aid"],
        "capacity": 400,
        "inside_now": 64,
        "counter_online": True,
        "lat": 36.688,
        "lng": 73.601,
    },
    {
        "valley": "Ghizer",
        "code": "S-02",
        "name": "Immit jamatkhana hill",
        "village": "Immit",
        "facilities": ["Drinking water", "Blankets"],
        "capacity": 150,
        "inside_now": 140,
        "counter_online": True,
        "lat": 36.741,
        "lng": 73.690,
    },
    {
        "valley": "Ghizer",
        "code": "S-03",
        "name": "Ishkoman polo ground",
        "village": "Ishkoman",
        "facilities": ["Drinking water", "Toilets", "Space for animals"],
        "capacity": 900,
        "inside_now": 0,
        "counter_online": True,
        "lat": 36.551,
        "lng": 73.640,
    },
    {
        "valley": "Ghizer",
        "code": "S-04",
        "name": "Tildas ridge",
        "village": "Tildas",
        "facilities": ["Tents"],
        "capacity": 120,
        "inside_now": 120,
        "counter_online": False,
        "lat": 36.255,
        "lng": 73.356,
    },
    {
        "valley": "Ghizer",
        "code": "S-07",
        "name": "Rawshan upper terrace",
        "village": "Rawshan",
        "facilities": ["Tents", "Drinking water"],
        "capacity": 250,
        "inside_now": 0,
        "counter_online": True,
        "lat": 36.250,
        "lng": 73.331,
    },
    {
        "valley": "Ghizer",
        "code": "S-08",
        "name": "Gupis polo ground",
        "village": "Gupis",
        "facilities": ["Drinking water", "Toilets", "Electricity"],
        "capacity": 800,
        "inside_now": 0,
        "counter_online": True,
        "lat": 36.233,
        "lng": 73.448,
    },
    {
        "valley": "Chitral",
        "code": "S-05",
        "name": "Golen high school",
        "village": "Golen",
        "facilities": ["Drinking water", "Toilets", "First aid", "Electricity"],
        "capacity": 600,
        "inside_now": 210,
        "counter_online": True,
        "lat": 35.981,
        "lng": 71.868,
    },
    {
        "valley": "Chitral",
        "code": "S-06",
        "name": "Booni college ground",
        "village": "Booni",
        "facilities": ["Drinking water", "Toilets", "Electricity"],
        "capacity": 1200,
        "inside_now": 0,
        "counter_online": True,
        "lat": 36.270,
        "lng": 72.255,
    },
]
