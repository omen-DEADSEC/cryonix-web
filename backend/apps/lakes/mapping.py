"""Turns the water outlines of an image into lake measurements (LM-02, LM-03).

Rules:
- An outline below the minimum size is left out.
- An outline that overlaps a known lake belongs to that lake, so a lake keeps its code. Water
  that overlaps no known lake is a new lake with the next free code.
- Where cloud hides a lake in the Sentinel-2 image, or there is no Sentinel-2 image, the
  Sentinel-1 radar image of the same days is used. With neither, the last result stays.
- Mapping never changes a level: only an officer's review does (LM-06, LM-07).
"""

from datetime import timedelta

from django.conf import settings
from django.contrib.gis.geos import MultiPolygon
from django.db import transaction
from django.utils import timezone

from .models import Lake, LakeMeasurement, SatelliteImage
from .source import get_source

EQUAL_AREA_SRID = 6933  # world map projection that keeps areas true
OPTICAL = SatelliteImage.Sensor.OPTICAL
RADAR = SatelliteImage.Sensor.RADAR


def area_ha(outline):
    flat = outline.transform(EQUAL_AREA_SRID, clone=True)
    return round(flat.area / 10_000, 2)


def is_under_cloud(outline, image):
    if not image.clouds:
        return False
    hidden = outline.intersection(image.clouds).area / outline.area
    return hidden >= settings.LAKE_CLOUD_LIMIT


def _latest_outline(lake):
    latest = lake.measurements.first()
    return latest.outline if latest else None


def _owner(outline, known):
    """The known lake that shares the most ground with the outline, or None."""
    shared = [(outline.intersection(shape).area, lake) for lake, shape in known if shape]
    area, lake = max(shared, key=lambda pair: pair[0], default=(0, None))
    return lake if area > 0 else None


def _next_code():
    last = Lake.objects.order_by("-code").values_list("code", flat=True).first()
    number = int(last.split("-")[1]) + 1 if last else 1
    return f"L-{number:03d}"


def _add_lake(outline, image):
    code = _next_code()
    return Lake.objects.create(
        code=code,
        name=f"New lake {code}",
        valley=image.valley,
        location=outline.centroid,
        past_max_ha=area_ha(outline),
        hazard_rank=Lake.objects.filter(valley=image.valley).count() + 1,
        is_sample=image.is_sample,
    )


def _lakes_in(image):
    """{lake: outline} for the water in the image that is large enough. Parts of one lake
    are joined; new lakes are added unless cloud touches them."""
    known = [
        (lake, _latest_outline(lake))
        for lake in Lake.objects.filter(valley=image.valley).prefetch_related("measurements")
    ]
    parts = {}
    for outline in get_source().outlines(image):
        if area_ha(outline) < settings.LAKE_MIN_AREA_HA:
            continue
        lake = _owner(outline, known)
        if lake is None:
            if is_under_cloud(outline, image):
                continue
            lake = _add_lake(outline, image)
            known.append((lake, outline))
        parts.setdefault(lake, []).append(outline)
    return {lake: MultiPolygon(shapes, srid=4326) for lake, shapes in parts.items()}


def _save(lake, image, outline):
    LakeMeasurement.objects.update_or_create(
        lake=lake, image=image, defaults={"outline": outline, "area_ha": area_ha(outline)}
    )


def _near(image):
    window = timedelta(days=settings.LAKE_RADAR_WINDOW_DAYS)
    return (image.acquired_at - window, image.acquired_at + window)


def _has_optical_result(lake, image):
    return lake.measurements.filter(
        image__sensor=OPTICAL, image__acquired_at__range=_near(image)
    ).exists()


def _map_optical(image):
    hidden = []
    for lake, outline in _lakes_in(image).items():
        if is_under_cloud(outline, image):
            hidden.append(lake)
        else:
            _save(lake, image, outline)
    if hidden:
        _use_radar_for(hidden, image)


def _use_radar_for(lakes, image):
    """Lakes hidden by cloud: take them from the nearest radar image that is already mapped.
    A radar image that comes later is handled by `_map_radar`."""
    radar_images = SatelliteImage.objects.filter(
        valley=image.valley,
        sensor=RADAR,
        mapped_at__isnull=False,
        acquired_at__range=_near(image),
    )
    nearest = min(
        radar_images, key=lambda radar: abs(radar.acquired_at - image.acquired_at), default=None
    )
    if nearest is None:
        return
    found = _lakes_in(nearest)
    for lake in lakes:
        if lake in found:
            _save(lake, nearest, found[lake])


def _map_radar(image):
    for lake, outline in _lakes_in(image).items():
        if not _has_optical_result(lake, image):
            _save(lake, image, outline)


@transaction.atomic
def map_image(image):
    if image.sensor == OPTICAL:
        _map_optical(image)
    else:
        _map_radar(image)
    image.mapped_at = timezone.now()
    image.save(update_fields=["mapped_at"])


def images_to_map():
    """Downloaded images whose lakes are not mapped yet: optical first, then oldest first."""
    waiting = SatelliteImage.objects.filter(
        status=SatelliteImage.Status.DOWNLOADED, mapped_at__isnull=True
    ).select_related("valley")
    return sorted(waiting, key=lambda image: (image.sensor != OPTICAL, image.acquired_at))
