"""TEMPORARY sample routes for CA-04 and CA-05.

Evacuation plans are drawn and approved in the Evacuation epic (EV-01 to EV-08). Until then
these invented routes and flood zones let the Android app be built and tested. They are NOT
real paths: nobody may use them to walk to safety. Every answer says `is_sample`.

Only `evacuation.py` reads this module. Points are (longitude, latitude). A route starts in the
village (places migration 0003) and ends at the safe point (monitoring sample data).
"""

from datetime import date

ROUTES = {
    "Badswat": {
        "approved_on": date(2026, 11, 20),
        "line": [(73.596, 36.685), (73.5975, 36.6863), (73.599, 36.6868), (73.601, 36.688)],
        "flood_zone": [
            (73.590, 36.695), (73.594, 36.695), (73.5955, 36.675), (73.591, 36.675),
            (73.590, 36.695),
        ],
    },
    "Immit": {
        "approved_on": date(2026, 11, 20),
        "line": [(73.694, 36.736), (73.6925, 36.7378), (73.6915, 36.7395), (73.690, 36.741)],
        "flood_zone": [
            (73.6955, 36.746), (73.700, 36.746), (73.700, 36.728), (73.6955, 36.728),
            (73.6955, 36.746),
        ],
    },
    "Ishkoman": {
        "approved_on": date(2026, 11, 22),
        "line": [(73.646, 36.546), (73.6445, 36.5478), (73.6418, 36.5492), (73.640, 36.551)],
        "flood_zone": [
            (73.648, 36.556), (73.653, 36.556), (73.653, 36.538), (73.648, 36.538),
            (73.648, 36.556),
        ],
    },
    "Tildas": {
        "approved_on": date(2026, 11, 22),
        "line": [(73.360, 36.251), (73.358, 36.2528), (73.356, 36.255)],
        "flood_zone": [
            (73.362, 36.258), (73.367, 36.258), (73.367, 36.244), (73.362, 36.244),
            (73.362, 36.258),
        ],
    },
    "Rawshan": {
        "approved_on": date(2026, 12, 28),
        "line": [(73.335, 36.246), (73.3338, 36.2476), (73.332, 36.2488), (73.331, 36.250)],
        "flood_zone": [
            (73.337, 36.252), (73.342, 36.252), (73.342, 36.240), (73.337, 36.240),
            (73.337, 36.252),
        ],
    },
    "Gupis": {
        "approved_on": date(2026, 12, 28),
        "line": [(73.443, 36.228), (73.4447, 36.2294), (73.4463, 36.2316), (73.448, 36.233)],
        "flood_zone": [
            (73.435, 36.236), (73.441, 36.236), (73.441, 36.222), (73.435, 36.222),
            (73.435, 36.236),
        ],
    },
    "Golen": {
        "approved_on": date(2026, 11, 25),
        "line": [(71.876, 35.977), (71.8735, 35.9785), (71.8705, 35.9795), (71.868, 35.981)],
        "flood_zone": [
            (71.878, 35.985), (71.884, 35.985), (71.884, 35.968), (71.878, 35.968),
            (71.878, 35.985),
        ],
    },
    "Booni": {
        "approved_on": date(2026, 11, 25),
        "line": [(72.248, 36.277), (72.2505, 36.2752), (72.2528, 36.2725), (72.255, 36.270)],
        "flood_zone": [
            (72.240, 36.285), (72.246, 36.285), (72.246, 36.262), (72.240, 36.262),
            (72.240, 36.285),
        ],
    },
}  # fmt: skip
