"""Turns the water outlines of an image into lake measurements (LM-02, LM-03).

Rules:
- An outline below the minimum size is left out.
- An outline that overlaps a known lake belongs to that lake, so a lake keeps its code. Water
  that overlaps no known lake is a new lake with the next free code.
- Where cloud hides a lake in the Sentinel-2 image, or there is no Sentinel-2 image, the
  Sentinel-1 radar image of the same days is used. With neither, the last result stays.
- Mapping never changes a level: only an officer's review does (LM-06, LM-07).
"""

from collections import Counter
from datetime import timedelta

from django.conf import settings
from django.contrib.gis.geos import MultiPolygon
from django.db import transaction
from django.db.models.functions import Length
from django.utils import timezone

from .models import Lake, LakeMeasurement, SatelliteImage
from .source import Water, get_source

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


def _known_lakes(valley):
    """[(lake, its newest outline)] of the valley. Only the newest outline is read."""
    newest = (
        LakeMeasurement.objects.filter(lake__valley=valley)
        .order_by("lake_id", "-image__acquired_at")
        .distinct("lake_id")
        .select_related("lake")
        .defer("lake__location")
    )
    return [(measurement.lake, measurement.outline) for measurement in newest]


def _boxes_touch(first, second):
    """Quick check on the bounding boxes, before the slow comparison of the shapes."""
    west, south, east, north = first
    other_west, other_south, other_east, other_north = second
    return (
        west <= other_east and other_west <= east and south <= other_north and other_south <= north
    )


def _owner(outline, known):
    """The known lake that shares the most ground with the outline, or None."""
    box = outline.extent
    shared = [
        (outline.intersection(shape).area, lake)
        for lake, shape, shape_box in known
        if _boxes_touch(box, shape_box)
    ]
    area, lake = max(shared, key=lambda pair: pair[0], default=(0, None))
    return lake if area > 0 else None


def _next_code():
    # Longest code first: L-1000 comes after L-999
    codes = Lake.objects.order_by(Length("code").desc(), "-code").values_list("code", flat=True)
    last = codes.first()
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


def _join(parts):
    """The parts of one lake as one `Water`. The lake is only as certain as its worst part."""
    agreements = [part.agreement_percent for part in parts if part.agreement_percent is not None]
    uncertain = [polygon for part in parts for polygon in part.uncertain or ()]
    return Water(
        outline=MultiPolygon([part.outline for part in parts], srid=4326),
        agreement_percent=min(agreements, default=None),
        uncertain=MultiPolygon(uncertain, srid=4326) if uncertain else None,
    )


def _lakes_in(image):
    """{lake: Water} for the water in the image that is large enough. Parts of one lake
    are joined; new lakes are added unless cloud touches them."""
    known = [(lake, shape, shape.extent) for lake, shape in _known_lakes(image.valley)]
    parts = {}
    for water in get_source().outlines(image):
        outline = water.outline
        if area_ha(outline) < settings.LAKE_MIN_AREA_HA:
            continue
        lake = _owner(outline, known)
        if lake is None:
            if is_under_cloud(outline, image):
                continue
            lake = _add_lake(outline, image)
            known.append((lake, outline, outline.extent))
        parts.setdefault(lake, []).append(water)
    return {lake: _join(found) for lake, found in parts.items()}


def _save(lake, image, water):
    LakeMeasurement.objects.update_or_create(
        lake=lake,
        image=image,
        defaults={
            "outline": water.outline,
            "area_ha": area_ha(water.outline),
            "agreement_percent": water.agreement_percent,
            "uncertain": water.uncertain,
        },
    )


def _near(image):
    window = timedelta(days=settings.LAKE_RADAR_WINDOW_DAYS)
    return (image.acquired_at - window, image.acquired_at + window)


def _map_optical(image):
    hidden = []
    for lake, water in _lakes_in(image).items():
        if is_under_cloud(water.outline, image):
            hidden.append(lake)
        else:
            _save(lake, image, water)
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
    """Use the radar result for a lake unless every optical image of these days shows it."""
    optical = SatelliteImage.objects.filter(
        valley=image.valley,
        sensor=OPTICAL,
        mapped_at__isnull=False,
        acquired_at__range=_near(image),
    )
    seen = Counter(LakeMeasurement.objects.filter(image__in=optical).values_list("lake", flat=True))
    optical_images = optical.count()
    for lake, water in _lakes_in(image).items():
        if optical_images == 0 or seen[lake.pk] < optical_images:
            _save(lake, image, water)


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
