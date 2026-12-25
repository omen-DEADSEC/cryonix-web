"""Small helpers for the lake tests: a moment in time, an image and a water outline."""

from datetime import datetime

from django.contrib.gis.geos import MultiPolygon, Point
from django.utils import timezone

from apps.lakes.models import SatelliteImage
from apps.lakes.source import Scene

METRES_PER_DEGREE = 111_320


def at(month, day, hour=10, minute=40):
    return timezone.make_aware(datetime(2026, month, day, hour, minute))


def water(lng, lat, radius_m=150):
    """A round water outline (radius 150 m = about 6 ha at this latitude)."""
    return Point(lng, lat, srid=4326).buffer(radius_m / METRES_PER_DEGREE)


def cloud_over(*lakes):
    return MultiPolygon([lake.location.buffer(0.02) for lake in lakes], srid=4326)


def add_image(valley, sensor, taken, clouds=None):
    return SatelliteImage.objects.create(
        valley=valley,
        scene_id=f"TEST_{sensor}_{valley.name}_{taken:%Y%m%d}",
        sensor=sensor,
        acquired_at=taken,
        cloud_percent=60 if clouds else None,
        clouds=clouds,
        status=SatelliteImage.Status.DOWNLOADED,
    )


class FakeSource:
    """Stands in for the image source: one optical scene per valley, and a switch to fail."""

    def __init__(self):
        self.search_error = None
        self.download_error = None
        self.found = []

    def search(self, valley, since, until):
        if self.search_error:
            raise self.search_error
        return [Scene(f"TEST_{valley.name}", "S2", until, cloud_percent=12)]

    def download(self, image):
        if self.download_error:
            raise self.download_error

    def outlines(self, image):
        return self.found
