"""Everything the app keeps on the phone, so that it works without internet (CA-05).

The answer carries an ETag. The phone sends it back (`If-None-Match`) when the network returns
and gets an empty 304 when nothing changed, which saves data on a weak connection.
"""

import hashlib
import json

from django.core.serializers.json import DjangoJSONEncoder

from apps.places.serializers import VillageSerializer

from .alerts import alert_history, village_status
from .evacuation import flood_zone, village_route
from .lakes import village_lakes
from .shelters import village_shelters

MAP_MARGIN = 0.02  # degrees around the village and its safe point, about 2 km


def _map_area(village, route):
    """The part of the map to download: around the village and its safe point."""
    points = [(village.location.x, village.location.y)] if village.location else []
    if route["safe_point"]:
        points.append((route["safe_point"]["lng"], route["safe_point"]["lat"]))
    if not points:
        return None
    lngs, lats = zip(*points, strict=True)
    return {
        "west": round(min(lngs) - MAP_MARGIN, 4),
        "south": round(min(lats) - MAP_MARGIN, 4),
        "east": round(max(lngs) + MAP_MARGIN, 4),
        "north": round(max(lats) + MAP_MARGIN, 4),
    }


def village_bundle(village):
    route = village_route(village)
    return {
        "village": VillageSerializer(village).data,
        "status": village_status(village),
        "evacuation": route,
        "flood_zone": flood_zone(village),
        "map_area": _map_area(village, route),
        "shelters": village_shelters(village),
        "lakes": village_lakes(village),
        "alerts": alert_history(village),
    }


def etag_of(bundle):
    """Changes only when the content does; the time of the answer does not count."""
    status = {key: value for key, value in bundle["status"].items() if key != "updated_at"}
    content = json.dumps({**bundle, "status": status}, cls=DjangoJSONEncoder, sort_keys=True)
    return f'"{hashlib.sha256(content.encode()).hexdigest()[:32]}"'
