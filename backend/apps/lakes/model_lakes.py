"""Real lakes mapped by the trained model (LM-02, LM-04, LM-09), from images of September 2020.

The model ran outside this project; `data/model_lakes_2020.geojson` holds its outlines, how far
the two models agree, and the parts that only one of them calls water. Each lake is stored as
if an image of its day had been mapped. The sample lakes stay: sample images and real images
never touch each other's lakes (see mapping.py).

The file does not hold every lake of the two districts, and one date shows no growth.
"""

import json
from collections import Counter
from datetime import datetime, time
from pathlib import Path

from django.contrib.gis.geos import GEOSGeometry, MultiPolygon
from django.db import transaction
from django.utils import timezone

from apps.places.models import Valley

from .hazard import rank_valley
from .mapping import area_ha, next_code
from .models import Lake, LakeMeasurement, SatelliteImage
from .source import MODEL_SCENES

DATA_FILE = Path(__file__).parent / "data" / "model_lakes_2020.geojson"
FULL_NAME = "Unnamed lake"
# The border of the picture cuts the lake, so its real area is larger
PART_NAME = "Unnamed lake (only part seen)"
NOON = time(12)  # the file gives the day of an image, not the hour


def _image(valley, day):
    """The image of one day. It shows a part of the valley only, so it is never mapped again."""
    taken = timezone.make_aware(datetime.combine(datetime.fromisoformat(day), NOON))
    image, _ = SatelliteImage.objects.get_or_create(
        scene_id=f"{MODEL_SCENES}{valley.name.upper()}_{taken:%m%d}",
        defaults={
            "valley": valley,
            "sensor": SatelliteImage.Sensor.OPTICAL,
            "acquired_at": taken,
            "status": SatelliteImage.Status.DOWNLOADED,
            "attempts": 1,
            "mapped_at": timezone.now(),
        },
    )
    return image


def _add_lake(feature, valley):
    values = feature["properties"]
    outline = GEOSGeometry(json.dumps(feature["geometry"]), srid=4326)
    uncertain = values["uncertain"]
    code = next_code()
    lake = Lake.objects.create(
        code=code,
        name=PART_NAME if values["only_part_seen"] else FULL_NAME,
        valley=valley,
        location=outline.point_on_surface,
        past_max_ha=area_ha(outline),
        hazard_rank=0,  # rank_valley sets it
    )
    LakeMeasurement.objects.create(
        lake=lake,
        image=_image(valley, values["image_date"]),
        outline=MultiPolygon(outline, srid=4326),
        area_ha=lake.past_max_ha,
        agreement_percent=values["agreement_percent"],
        uncertain=GEOSGeometry(json.dumps(uncertain), srid=4326) if uncertain else None,
    )


def _imported_images():
    return SatelliteImage.objects.filter(scene_id__startswith=MODEL_SCENES)


@transaction.atomic
def add_model_lakes():
    """{valley name: lakes added}; empty when they are here already. Nobody is notified: these
    lakes are not news."""
    if _imported_images().exists():
        return {}
    features = json.loads(DATA_FILE.read_text(encoding="utf-8"))["features"]
    valleys = {valley.name: valley for valley in Valley.objects.all()}
    for feature in features:
        _add_lake(feature, valleys[feature["properties"]["valley"]])
    added = Counter(feature["properties"]["valley"] for feature in features)
    for name in added:
        rank_valley(valleys[name])
    return dict(added)


@transaction.atomic
def remove_model_lakes():
    """Undo the import. Lakes that also have a later result stay. Returns how many are gone."""
    images = _imported_images()
    lakes = Lake.objects.filter(measurements__image__in=images)
    later = LakeMeasurement.objects.exclude(image__in=images).values("lake")
    only_imported = lakes.exclude(pk__in=later)
    removed = only_imported.count()
    Lake.objects.filter(pk__in=list(only_imported.values_list("pk", flat=True))).delete()
    LakeMeasurement.objects.filter(image__in=images).delete()
    valleys = list(Valley.objects.filter(images__in=images).distinct())
    images.delete()
    for valley in valleys:
        rank_valley(valley)
    return removed
