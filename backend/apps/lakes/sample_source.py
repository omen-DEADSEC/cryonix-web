"""TEMPORARY image source: invented Sentinel passes and lake outlines (see source.py).

It replaces nothing real. Sentinel-2 "passes" every 5 days and Sentinel-1 every 6 days after
the sample history of migration 0002, with a fixed pattern of cloud and of failed downloads,
so that every rule (radar under cloud, retry, minimum size) can be seen and tested. The same
date always gives the same answer. Delete this file once the trained model is connected.
"""

from datetime import datetime, timedelta

from django.contrib.gis.geos import MultiPolygon, Point, Polygon
from django.utils import timezone

from .agreement import compare_models
from .models import Lake, SatelliteImage
from .source import Scene, SourceError, Water

# First pass after the sample history, per valley, and the days between passes
FIRST_PASS = {
    "Ghizer": {"S2": (2026, 12, 17), "S1": (2026, 12, 15)},
    "Chitral": {"S2": (2026, 12, 18), "S1": (2026, 12, 16)},
}
HISTORY_END = datetime(2026, 12, 14, tzinfo=timezone.get_default_timezone())
DAYS_BETWEEN = {"S2": 5, "S1": 6}
PASS_TIME = {"S2": (10, 40), "S1": (18, 5)}

CLOUD_PATTERN = (12, 64, 8, 91, 21)  # percent, repeated pass after pass
SIZE_PATTERN = (0.008, 0.015, 0.011, 0.019, 0.013)  # share of the area, repeated
# Lakes that change after the history, so that the review queue has something to show (LM-06)
LAKE_CHANGE = {"L-002": -0.08, "L-003": 0.17}
# How much larger the second, invented model draws each lake (LM-09); 0.1 for the others
SECOND_MODEL = {"L-001": 0.064, "L-002": 0.136, "L-003": 0.64, "L-004": 0.087}
FAILS_FIRST_TIME = 3  # every third Sentinel-1 download fails on its first try


def _pass_number(sensor, acquired_at, valley_name):
    year, month, day = FIRST_PASS[valley_name][sensor]
    first = datetime(year, month, day).date()
    return (timezone.localdate(acquired_at) - first).days // DAYS_BETWEEN[sensor]


def _clouds_over(lakes):
    if not lakes:
        return None
    return MultiPolygon([lake.location.buffer(0.02) for lake in lakes], srid=4326)


def _covered_lakes(valley, percent):
    """The lakes under cloud: none, every second one, or all, by cloud cover."""
    lakes = list(Lake.objects.filter(valley=valley, is_sample=True).order_by("code"))
    if percent >= 85:
        return lakes
    return lakes[::2] if percent >= 50 else []


def search(valley, since, until):
    scenes = []
    for sensor, (year, month, day) in FIRST_PASS.get(valley.name, {}).items():
        taken = timezone.make_aware(datetime(year, month, day, *PASS_TIME[sensor]))
        number = 0
        while taken <= until:
            if taken >= since:
                percent = CLOUD_PATTERN[number % len(CLOUD_PATTERN)] if sensor == "S2" else None
                covered = _covered_lakes(valley, percent) if sensor == "S2" else []
                scenes.append(
                    Scene(
                        scene_id=f"SAMPLE_{sensor}_{valley.name.upper()}_{taken:%Y%m%d}",
                        sensor=sensor,
                        acquired_at=taken,
                        cloud_percent=percent,
                        clouds=_clouds_over(covered),
                        is_sample=True,
                    )
                )
            taken += timedelta(days=DAYS_BETWEEN[sensor])
            number += 1
    return scenes


def download(image):
    if image.sensor != SatelliteImage.Sensor.RADAR or image.attempts > 1:
        return
    number = _pass_number(image.sensor, image.acquired_at, image.valley.name)
    if number % FAILS_FIRST_TIME == 1:
        raise SourceError("The image server did not answer in time (sample failure).")


def _resized(outline, share):
    """The outline grown or shrunk around its centre so that its area changes by `share`."""
    centre = outline.centroid
    factor = (1 + share) ** 0.5
    return Polygon(
        [
            (centre.x + (x - centre.x) * factor, centre.y + (y - centre.y) * factor)
            for x, y in outline.exterior_ring.coords
        ],
        srid=4326,
    )


def _pond_beside(point):
    """A pond of about 0.4 ha next to a lake: below the minimum size, so it is left out."""
    return Point(point.x + 0.02, point.y + 0.01, srid=4326).buffer(0.00035)


def outlines(image):
    number = _pass_number(image.sensor, image.acquired_at, image.valley.name)
    share = SIZE_PATTERN[number % len(SIZE_PATTERN)]
    lakes = list(Lake.objects.filter(valley=image.valley, is_sample=True).order_by("code"))
    found = []
    for lake in lakes:
        known = lake.measurements.filter(image__acquired_at__lt=HISTORY_END).first()
        change = (1 + share) * (1 + LAKE_CHANGE.get(lake.code, 0)) - 1
        second = SECOND_MODEL.get(lake.code, 0.1)
        for part in known.outline if known else []:
            first_model = _resized(part, change)
            found.append(compare_models([first_model, _resized(first_model, second)]))
    if lakes:
        found.append(Water(_pond_beside(lakes[0].location)))
    return found
