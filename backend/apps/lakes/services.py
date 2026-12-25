"""Lakes, their area history and the image downloads, ready for the pages (LM-01 to LM-05).

`apps.monitoring.services` uses `lake_rows` for the overview, reports and notifications too.
"""

import json
from collections import Counter
from datetime import timedelta

from django.db.models import Max, Prefetch
from django.utils import timezone

from .models import FetchRun, Lake, LakeMeasurement, SatelliteImage

GROWTH_DAYS = 30
GROWTH_TOLERANCE_DAYS = 15
COMPARE_IMAGES = 6  # newest images offered for the side-by-side view
RECENT_IMAGES = 10
OVERDUE_AFTER = timedelta(hours=36)  # the daily job has missed a day


def percent_change(new, old):
    return round((new / old - 1) * 100, 1)


def _lakes():
    measured = LakeMeasurement.objects.select_related("image").defer("outline", "image__clouds")
    return (
        Lake.objects.select_related("valley")
        .prefetch_related(Prefetch("measurements", queryset=measured, to_attr="history"))
        .order_by("valley__name", "hazard_rank", "code")
    )


def _growth_30_days(history):
    """Change against the measurement closest to 30 days before the newest one."""
    if not history:
        return None
    newest = history[0]
    target = newest.image.acquired_at - timedelta(days=GROWTH_DAYS)
    earlier = min(history, key=lambda item: abs(item.image.acquired_at - target))
    if abs(earlier.image.acquired_at - target) > timedelta(days=GROWTH_TOLERANCE_DAYS):
        return None
    return percent_change(newest.area_ha, earlier.area_ha)


def _newest_optical_pass():
    """{valley id: time of its newest mapped Sentinel-2 image}"""
    return dict(
        SatelliteImage.objects.filter(sensor=SatelliteImage.Sensor.OPTICAL, mapped_at__isnull=False)
        .order_by()
        .values_list("valley")
        .annotate(Max("acquired_at"))
    )


def _row(lake, lakes_in_valley, newest_pass):
    newest = lake.history[0]
    passed_at = newest.image.acquired_at
    return {
        "code": lake.code,
        "name": lake.name,
        "valley": lake.valley.name,
        "district": lake.valley.district,
        "dam_type": lake.dam_type,
        "lat": lake.location.y,
        "lng": lake.location.x,
        "level": lake.level,
        "area_ha": newest.area_ha,
        "past_max_ha": lake.past_max_ha,
        "area_change_percent": percent_change(newest.area_ha, lake.past_max_ha),
        "growth_30_days_percent": _growth_30_days(lake.history),
        "hazard_rank": lake.hazard_rank,
        "lakes_in_valley": lakes_in_valley,
        "last_pass": timezone.localdate(passed_at),
        "last_pass_at": passed_at,
        "sensor": newest.image.sensor,
        "sensor_name": newest.image.get_sensor_display(),
        # A newer optical image exists, but cloud (and no radar image) hid this lake
        "is_under_cloud": newest_pass.get(lake.valley_id, passed_at)
        > passed_at + timedelta(days=1),
        "is_sample": lake.is_sample,
    }


def lake_rows(**filters):
    """Every lake with a result, by valley and hazard rank. `filters` as for Lake.objects."""
    lakes = [lake for lake in _lakes().filter(**filters) if lake.history]
    totals = Counter(Lake.objects.values_list("valley_id", flat=True))
    newest_pass = _newest_optical_pass()
    return [_row(lake, totals[lake.valley_id], newest_pass) for lake in lakes]


def _compare_images(code):
    newest = LakeMeasurement.objects.filter(lake__code=code).select_related("image")
    return [
        {
            "scene_id": item.image.scene_id,
            "acquired_at": item.image.acquired_at,
            "sensor": item.image.sensor,
            "sensor_name": item.image.get_sensor_display(),
            "cloud_percent": item.image.cloud_percent,
            "area_ha": item.area_ha,
            "outline": json.loads(item.outline.geojson),
        }
        for item in newest[:COMPARE_IMAGES]
    ]


def lake_details(code):
    """What the lake page adds to a row: history, images with outlines and the notes (LM-05)."""
    lake = _lakes().prefetch_related("notes").get(code=code)
    return {
        "elevation_m": lake.elevation_m,
        "first_village": lake.first_village,
        "village_distance_km": lake.village_distance_km,
        "history": [
            {
                "acquired_at": item.image.acquired_at,
                "area_ha": item.area_ha,
                "sensor_name": item.image.get_sensor_display(),
            }
            for item in reversed(lake.history)
        ],
        "images": _compare_images(code),
        "notes": [
            {
                "subject": note.subject,
                "subject_name": note.get_subject_display(),
                "state": note.state,
                "state_name": note.get_state_display(),
                "text": note.text,
            }
            for note in lake.notes.all()
        ],
    }


# ---------- System status page (LM-01) ----------


def _image_row(image):
    return {
        "scene_id": image.scene_id,
        "valley": image.valley.name,
        "sensor_name": image.get_sensor_display(),
        "acquired_at": image.acquired_at,
        "cloud_percent": image.cloud_percent,
        "status": image.status,
        "status_name": image.get_status_display(),
        "attempts": image.attempts,
        "last_error": image.last_error,
        "last_try_at": image.last_try_at,
        "is_sample": image.is_sample,
    }


def image_status(valleys, now=None):
    """The last daily run, downloads that failed, and the newest images of these valleys."""
    now = now or timezone.now()
    run = FetchRun.objects.first()
    images = SatelliteImage.objects.filter(valley__in=valleys).select_related("valley")
    not_here = [SatelliteImage.Status.RETRY, SatelliteImage.Status.FAILED]
    return {
        "last_run": run
        and {
            "started_at": run.started_at,
            "status": run.status,
            "status_name": run.get_status_display(),
            "new_images": run.new_images,
            "problems": run.problems,
        },
        "is_overdue": run is None or now - run.started_at > OVERDUE_AFTER,
        "failed_downloads": [_image_row(image) for image in images.filter(status__in=not_here)],
        "recent_images": [_image_row(image) for image in images[:RECENT_IMAGES]],
    }
