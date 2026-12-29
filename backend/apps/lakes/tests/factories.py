"""Small helpers for the lake tests: a moment in time, an image, an outline, a forecast."""

from datetime import datetime, timedelta

from django.contrib.gis.geos import MultiPolygon, Point
from django.utils import timezone

from apps.lakes.models import LakeMeasurement, SatelliteImage
from apps.lakes.source import Scene, Water
from apps.lakes.weather import Forecast, WeatherError
from apps.system_settings.services import load_settings

METRES_PER_DEGREE = 111_320


def at(month, day, hour=10, minute=40, year=2026):
    return timezone.make_aware(datetime(year, month, day, hour, minute))


def water(lng, lat, radius_m=150):
    """A round water outline (radius 150 m = about 6 ha at this latitude)."""
    return Point(lng, lat, srid=4326).buffer(radius_m / METRES_PER_DEGREE)


def cloud_over(*lakes):
    return MultiPolygon([lake.location.buffer(0.02) for lake in lakes], srid=4326)


def add_image(valley, sensor, taken, clouds=None):
    """A sample image, because the lakes of the tests are sample lakes."""
    return SatelliteImage.objects.create(
        valley=valley,
        scene_id=f"TEST_{sensor}_{valley.name}_{taken:%Y%m%d}",
        sensor=sensor,
        acquired_at=taken,
        cloud_percent=60 if clouds else None,
        clouds=clouds,
        status=SatelliteImage.Status.DOWNLOADED,
        is_sample=True,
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
        return [Scene(f"TEST_{valley.name}", "S2", until, cloud_percent=12, is_sample=True)]

    def download(self, image):
        if self.download_error:
            raise self.download_error

    def outlines(self, image):
        return [item if isinstance(item, Water) else Water(item) for item in self.found]


def measure(lake, taken, area_ha, agreement_percent=None):
    """A new result of a lake with this area; its outline does not matter to the rules."""
    image = add_image(lake.valley, "S2", taken)
    return LakeMeasurement.objects.create(
        lake=lake,
        image=image,
        outline=MultiPolygon(water(lake.location.x, lake.location.y), srid=4326),
        area_ha=area_ha,
        agreement_percent=agreement_percent,
    )


def weather_days(above_normal, freezing_level_m=5200, rain_mm=0, start=None):
    """One day for each number: how many degrees it is above the normal of 10 °C."""
    start = start or timezone.localdate()
    return [
        {
            "date": (start + timedelta(days=number)).isoformat(),
            "max_temp_c": 10 + degrees,
            "freezing_level_m": freezing_level_m,
            "rain_mm": rain_mm,
        }
        for number, degrees in enumerate(above_normal)
    ]


CALM = weather_days([0] * 7)
HEAT_WAVE = weather_days([1, 6, 7, 5, 1, 0, 0])


class FakeWeather:
    """Stands in for Open-Meteo. The normal temperature is 10 °C on every day of the year."""

    def __init__(self, days=None):
        self.days = days or CALM
        self.fails = False
        self.normals_read = 0

    def forecast(self, lake):
        if self.fails:
            raise WeatherError("No answer.")
        return Forecast(days=self.days, elevation_m=lake.elevation_m, source="Test")

    def normals(self, lake):
        self.normals_read += 1
        first = datetime(2024, 1, 1)
        year = [first + timedelta(days=number) for number in range(366)]
        return 2016, 2025, {f"{day:%m-%d}": 10.0 for day in year}


def change_settings(**values):
    """Save other limits, as the Settings page does."""
    limits = load_settings()
    for name, value in values.items():
        setattr(limits, name, value)
    limits.save()
