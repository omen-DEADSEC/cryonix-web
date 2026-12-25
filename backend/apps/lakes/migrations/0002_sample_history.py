"""TEMPORARY sample lakes with a year of invented images and outlines (see sample_source.py).

The same five lakes as in Sprint 1. Every row is marked is_sample, so they can be removed in
one step when real images arrive. Names, positions and numbers are invented; they are not
observations. The areas are in hectares, one per pass; None = the lake was under cloud.
"""

from datetime import datetime
from math import cos, pi, radians, sin

from django.contrib.gis.geos import MultiPolygon, Point, Polygon
from django.db import migrations
from django.utils import timezone

EQUAL_AREA_SRID = 6933

# (month, day, cloud percent) of the Sentinel-2 passes in 2026
PASSES = {
    "Ghizer": [
        (1, 15, 5), (2, 14, 18), (3, 16, 10), (4, 15, 22), (5, 15, 7), (6, 14, 3), (7, 14, 88),
        (8, 13, 11), (9, 12, 4), (10, 12, 2), (11, 12, 9), (12, 7, 6), (12, 12, 41),
    ],
    "Chitral": [
        (1, 16, 9), (2, 15, 14), (3, 17, 25), (4, 16, 6), (5, 16, 12), (6, 15, 5), (7, 15, 93),
        (8, 14, 8), (9, 13, 3), (10, 13, 7), (11, 13, 10), (12, 8, 4), (12, 13, 38),
    ],
}  # fmt: skip
# The July pass was under cloud, so the radar image of the next day was used
RADAR = {"Ghizer": (7, 15), "Chitral": (7, 16)}
CLOUDY_PASS = 6

LAKES = [
    {
        "code": "L-001", "name": "Badswat upper lake", "valley": "Ghizer",
        "lat": 36.735, "lng": 73.582, "dam_type": "Moraine-dammed", "elevation_m": 4210,
        "first_village": "Badswat", "village_distance_km": 4.2,
        "level": "watch", "past_max_ha": 16.7, "hazard_rank": 1,
        "areas": [14.1, 14.0, 14.2, 14.6, 15.1, 15.8, 16.2, 16.7, 16.6, 16.4, 16.6, 18.2, 18.4],
        "notes": [
            ("glacier", "normal", "Speed within normal range"),
            ("slope", "moving", "Slow movement detected"),
            ("dam", "stable", "No change in 6 passes"),
        ],
    },
    {
        "code": "L-002", "name": "Immit moraine lake", "valley": "Ghizer",
        "lat": 36.752, "lng": 73.705, "dam_type": "Moraine-dammed", "elevation_m": 3980,
        "first_village": "Immit", "village_distance_km": 7.5,
        "level": "advisory", "past_max_ha": 8.7, "hazard_rank": 2,
        "areas": [7.6, 7.6, 7.7, 7.9, 8.1, 8.4, 8.6, 8.7, 8.6, 8.6, 8.7, 9.1, 9.2],
        "notes": [
            ("glacier", "normal", "Speed within normal range"),
            ("slope", "stable", "No movement detected"),
            ("dam", "changed", "Lower on the north side than in summer"),
        ],
    },
    {
        "code": "L-003", "name": "Tildas glacier pond", "valley": "Ghizer",
        "lat": 36.262, "lng": 73.338, "dam_type": "Ice-contact", "elevation_m": 4350,
        "first_village": "Tildas", "village_distance_km": 9.8,
        "level": "baseline", "past_max_ha": 4.6, "hazard_rank": 3,
        "areas": [3.9, 3.9, 4.0, 4.1, 4.3, 4.5, 4.6, 4.5, 4.4, 4.3, 4.2, 4.2, None],
        "notes": [
            ("glacier", "normal", "Speed within normal range"),
            ("slope", "stable", "No movement detected"),
            ("dam", "stable", "No change in 6 passes"),
        ],
    },
    {
        "code": "L-004", "name": "Golen Gol upper lake", "valley": "Chitral",
        "lat": 36.035, "lng": 71.905, "dam_type": "Moraine-dammed", "elevation_m": 4080,
        "first_village": "Golen", "village_distance_km": 5.6,
        "level": "warning", "past_max_ha": 10.5, "hazard_rank": 1,
        "areas": [8.6, 8.6, 8.8, 9.1, 9.5, 9.9, 10.3, 10.5, 10.4, 10.4, 10.9, 12.5, 12.9],
        "notes": [
            ("glacier", "moving", "Faster than in the last two years"),
            ("slope", "moving", "Slow movement detected"),
            ("dam", "changed", "Seepage visible at the foot"),
        ],
    },
    {
        "code": "L-005", "name": "Booni side lake", "valley": "Chitral",
        "lat": 36.312, "lng": 72.262, "dam_type": "Bedrock-dammed", "elevation_m": 3890,
        "first_village": "Booni", "village_distance_km": 6.1,
        "level": "baseline", "past_max_ha": 3.5, "hazard_rank": 2,
        "areas": [3.0, 3.0, 3.1, 3.2, 3.3, 3.4, 3.5, 3.5, 3.4, 3.4, 3.3, 3.3, None],
        "notes": [
            ("glacier", "normal", "Speed within normal range"),
            ("slope", "stable", "No movement detected"),
            ("dam", "stable", "Bedrock, no change expected"),
        ],
    },
]  # fmt: skip

# Fields of LAKES that are stored on the lake as they are
LAKE_FIELDS = (
    "name", "dam_type", "elevation_m", "first_village", "village_distance_km", "level",
    "past_max_ha", "hazard_rank",
)  # fmt: skip


def _shape(lake, area_ha):
    """An uneven oval around the lake's position with the given area."""
    shift = sum(ord(letter) for letter in lake["name"])

    def ring(size):
        points = []
        for step in range(28):
            angle = 2 * pi * step / 28
            radius = size * (1 + 0.14 * sin(3 * angle + shift) + 0.07 * cos(5 * angle + shift))
            points.append(
                (
                    lake["lng"] + 1.45 * radius * cos(angle) / cos(radians(lake["lat"])),
                    lake["lat"] + 0.75 * radius * sin(angle),
                )
            )
        return Polygon([*points, points[0]], srid=4326)

    trial = ring(0.002)
    trial_ha = trial.transform(EQUAL_AREA_SRID, clone=True).area / 10_000
    return MultiPolygon(ring(0.002 * (area_ha / trial_ha) ** 0.5), srid=4326)


def _add_image(apps, valley, sensor, taken, percent=None, clouds=None):
    SatelliteImage = apps.get_model("lakes", "SatelliteImage")
    return SatelliteImage.objects.create(
        valley=valley,
        scene_id=f"SAMPLE_{sensor}_{valley.name.upper()}_{taken:%Y%m%d}",
        sensor=sensor,
        acquired_at=taken,
        cloud_percent=percent,
        clouds=clouds,
        status="downloaded",
        attempts=1,
        last_try_at=taken,
        mapped_at=taken,
        is_sample=True,
    )


def _measure(apps, saved, lake, image, area_ha):
    apps.get_model("lakes", "LakeMeasurement").objects.create(
        lake=saved, image=image, outline=_shape(lake, area_ha), area_ha=area_ha
    )


def _add_lake(apps, lake, valley):
    saved = apps.get_model("lakes", "Lake").objects.create(
        code=lake["code"],
        valley=valley,
        location=Point(lake["lng"], lake["lat"], srid=4326),
        is_sample=True,
        **{field: lake[field] for field in LAKE_FIELDS},
    )
    LakeNote = apps.get_model("lakes", "LakeNote")
    for subject, state, text in lake["notes"]:
        LakeNote.objects.create(lake=saved, subject=subject, state=state, text=text)
    return saved


def add_history(apps, schema_editor):
    Valley = apps.get_model("places", "Valley")
    for valley in Valley.objects.filter(name__in=PASSES):
        lakes = [(lake, _add_lake(apps, lake, valley)) for lake in LAKES if lake["valley"] == valley.name]
        month, day = RADAR[valley.name]
        radar = _add_image(apps, valley, "S1", timezone.make_aware(datetime(2026, month, day, 18, 5)))
        for number, (month, day, percent) in enumerate(PASSES[valley.name]):
            cloudy = number == CLOUDY_PASS
            hidden = [saved for lake, saved in lakes if cloudy or lake["areas"][number] is None]
            clouds = MultiPolygon([lake.location.buffer(0.02) for lake in hidden]) if hidden else None
            taken = timezone.make_aware(datetime(2026, month, day, 10, 40))
            optical = _add_image(apps, valley, "S2", taken, percent, clouds)
            for lake, saved in lakes:
                if lake["areas"][number] is not None:
                    _measure(apps, saved, lake, radar if cloudy else optical, lake["areas"][number])


def remove_history(apps, schema_editor):
    apps.get_model("lakes", "Lake").objects.filter(is_sample=True).delete()
    apps.get_model("lakes", "SatelliteImage").objects.filter(is_sample=True).delete()


class Migration(migrations.Migration):
    dependencies = [("lakes", "0001_initial"), ("places", "0002_pilot_valleys")]

    operations = [migrations.RunPython(add_history, remove_history)]
