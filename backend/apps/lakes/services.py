"""Lakes, their area history and the image downloads, ready for the pages (LM-01 to LM-05).

`apps.monitoring.services` uses `lake_rows` for the overview, reports and notifications too.
"""

import json
from collections import Counter
from dataclasses import asdict
from datetime import datetime, time, timedelta

from django.conf import settings
from django.db.models import F, Max, Prefetch, Window
from django.utils import timezone

from apps.system_settings.services import load_settings

from .agreement import needs_review
from .hazard import hazard_factors
from .models import FetchRun, Lake, LakeMeasurement, SatelliteImage
from .source import MODEL_SCENES

GROWTH_DAYS = 30
GROWTH_TOLERANCE_DAYS = 15
COMPARE_IMAGES = 6  # newest images offered for the side-by-side view
RECENT_IMAGES = 10
OVERDUE_EXTRA = timedelta(hours=12)  # late by this much: the job does not run any more
LONGEST_RUN = timedelta(hours=1)  # Kubernetes stops a run after an hour


def percent_change(new, old):
    """None when there was no water before, because growth from nothing has no percentage."""
    return round((new / old - 1) * 100, 1) if old else None


def _measurements():
    return LakeMeasurement.objects.select_related("image").defer(
        "outline", "uncertain", "image__clouds"
    )


def _lakes():
    """Lakes with `recent`: the results that a row needs (the newest one and the weeks before
    it), newest first. The whole history is read only for the page of one lake."""
    recent = _measurements().annotate(
        newest_at=Window(Max("image__acquired_at"), partition_by=F("lake"))
    )
    recent = recent.filter(
        image__acquired_at__gte=F("newest_at") - timedelta(days=GROWTH_DAYS + GROWTH_TOLERANCE_DAYS)
    )
    return (
        Lake.objects.select_related("valley")
        .prefetch_related(Prefetch("measurements", queryset=recent, to_attr="recent"))
        .order_by("valley__name", "hazard_rank", "code")
    )


def _growth_30_days(recent):
    """Change against the measurement closest to 30 days before the newest one."""
    newest = recent[0]
    target = newest.image.acquired_at - timedelta(days=GROWTH_DAYS)
    earlier = min(recent, key=lambda item: abs(item.image.acquired_at - target))
    if abs(earlier.image.acquired_at - target) > timedelta(days=GROWTH_TOLERANCE_DAYS):
        return None
    return percent_change(newest.area_ha, earlier.area_ha)


def _newest_optical_pass():
    """{(valley id, is it sample data): time of its newest mapped Sentinel-2 image}

    The images of the 2020 import show only parts of a valley: a lake that is missing in one of
    them was outside the picture, not under cloud."""
    images = SatelliteImage.objects.filter(
        sensor=SatelliteImage.Sensor.OPTICAL, mapped_at__isnull=False
    ).exclude(scene_id__startswith=MODEL_SCENES)
    newest = images.order_by().values("valley", "is_sample").annotate(at=Max("acquired_at"))
    return {(row["valley"], row["is_sample"]): row["at"] for row in newest}


def _is_under_cloud(result, newest_pass):
    """A newer optical image exists that did not show this lake. A radar result stands in for
    the optical images of the same days, so it only counts as old after those days."""
    covered_until = result.image.acquired_at
    if result.image.sensor == SatelliteImage.Sensor.RADAR:
        covered_until += timedelta(days=settings.LAKE_RADAR_WINDOW_DAYS)
    return newest_pass is not None and newest_pass > covered_until


def _row(lake, lakes_in_valley, newest_pass):
    newest = lake.recent[0]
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
        "growth_30_days_percent": _growth_30_days(lake.recent),
        "agreement_percent": newest.agreement_percent,
        "needs_review": needs_review(newest.agreement_percent),
        "hazard_score": lake.hazard_score,
        "hazard_rank": lake.hazard_rank,
        "lakes_in_valley": lakes_in_valley,
        "last_pass": timezone.localdate(passed_at),
        "last_pass_at": passed_at,
        "sensor": newest.image.sensor,
        "sensor_name": newest.image.get_sensor_display(),
        "is_under_cloud": _is_under_cloud(
            newest, newest_pass.get((lake.valley_id, lake.is_sample))
        ),
        "is_sample": lake.is_sample,
    }


def lake_rows(**filters):
    """Every lake with a result, by valley and hazard rank. `filters` as for Lake.objects."""
    lakes = [lake for lake in _lakes().filter(**filters) if lake.recent]
    totals = Counter(Lake.objects.values_list("valley_id", flat=True))
    newest_pass = _newest_optical_pass()
    return [_row(lake, totals[lake.valley_id], newest_pass) for lake in lakes]


def last_results(valley_name, start, end):
    """The last result of each lake between two days (both included), for the reports (DR-03)."""
    first = timezone.make_aware(datetime.combine(start, time.min))
    after = timezone.make_aware(datetime.combine(end + timedelta(days=1), time.min))
    results = (
        _measurements()
        .filter(
            lake__valley__name=valley_name,
            image__acquired_at__gte=first,
            image__acquired_at__lt=after,
        )
        .order_by("lake_id", "-image__acquired_at")
        .distinct("lake_id")
        .select_related("lake", "image")
    )
    return [
        {
            "code": result.lake.code,
            "name": result.lake.name,
            "level": result.lake.level,
            "area_ha": result.area_ha,
            "area_change_percent": percent_change(result.area_ha, result.lake.past_max_ha),
            "hazard_rank": result.lake.hazard_rank,
            "last_pass": timezone.localdate(result.image.acquired_at),
        }
        for result in sorted(results, key=lambda result: result.lake.hazard_rank)
    ]


def image_with_outline(result):
    """The image of a result with the outline that was found in it, for the maps."""
    return {
        "scene_id": result.image.scene_id,
        "acquired_at": result.image.acquired_at,
        "sensor": result.image.sensor,
        "sensor_name": result.image.get_sensor_display(),
        "cloud_percent": result.image.cloud_percent,
        "area_ha": result.area_ha,
        "outline": json.loads(result.outline.geojson),
        "agreement_percent": result.agreement_percent,
        "uncertain": json.loads(result.uncertain.geojson) if result.uncertain else None,
    }


def _compare_images(code):
    newest = LakeMeasurement.objects.filter(lake__code=code).select_related("image")
    return [image_with_outline(item) for item in newest[:COMPARE_IMAGES]]


def lake_details(code):
    """What the lake page adds to a row: history, images with outlines and the notes (LM-05),
    and the factors behind the hazard score (LM-10)."""
    lake = Lake.objects.prefetch_related("notes").get(code=code)
    history = list(_measurements().filter(lake=lake).order_by("image__acquired_at"))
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
            for item in history
        ],
        "images": _compare_images(code),
        "hazard_factors": [asdict(f) for f in hazard_factors(lake, history[-1].area_ha)],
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


def _run_row(run, now):
    if run is None:
        return None
    stopped = run.finished_at is None and now - run.started_at > LONGEST_RUN
    return {
        "started_at": run.started_at,
        "status": FetchRun.Status.PROBLEMS if stopped else run.status,
        "status_name": "Stopped before the end" if stopped else run.get_status_display(),
        "new_images": run.new_images,
        "problems": run.problems,
    }


def image_status(valleys, now=None):
    """The last daily run, downloads that failed, and the newest images of these valleys."""
    now = now or timezone.now()
    run = FetchRun.objects.first()
    every_hours = load_settings().satellite_check_hours
    allowed = timedelta(hours=every_hours) + OVERDUE_EXTRA
    images = SatelliteImage.objects.filter(valley__in=valleys).select_related("valley")
    not_here = [SatelliteImage.Status.RETRY, SatelliteImage.Status.FAILED]
    return {
        "last_run": _run_row(run, now),
        "check_every_hours": every_hours,
        "is_overdue": run is None or now - run.started_at > allowed,
        "failed_downloads": [_image_row(image) for image in images.filter(status__in=not_here)],
        "recent_images": [_image_row(image) for image in images[:RECENT_IMAGES]],
    }
