"""TEMPORARY sample values for LM-06 to LM-10 on the sample lakes of migration 0002.

Model agreement and uncertain parts of every outline, people downstream, the dates of the
notes, the hazard scores, and the reviews that explain the levels the sample lakes already
have. Sample images after the history are mapped again on the next run of the daily job, because
the sample source now lets two lakes change. All invented; only rows with is_sample are touched.
"""

from datetime import date, datetime

from django.contrib.gis.geos import MultiPolygon, Polygon
from django.db import migrations
from django.utils import timezone

# How much larger a second, invented model draws the lake, and the agreement that gives
SECOND_MODEL = {
    "L-001": (0.064, 94),
    "L-002": (0.136, 88),
    "L-003": (0.64, 61),
    "L-004": (0.087, 92),
    "L-005": (0.1, 91),
}
# Not known for L-003 and L-005: their valleys are not in the sample exposure data
PEOPLE = {"L-001": 1180, "L-002": 310, "L-004": 990}
# As apps/lakes/hazard.py works them out (a test compares them): score, rank in the valley
HAZARD = {
    "L-001": (88, 1), "L-002": (41, 2), "L-003": (29, 3), "L-004": (93, 1), "L-005": (18, 2),
}  # fmt: skip
NOTES_COMPARED = (date(2026, 10, 12), date(2026, 11, 12))

# Area flags that were confirmed: past maximum, day of it, new area, its day
REVIEWS = {
    "L-001": (16.7, date(2026, 8, 13), 18.2, date(2026, 12, 7)),
    "L-002": (8.7, date(2026, 8, 13), 9.2, date(2026, 12, 12)),
    "L-004": (10.5, date(2026, 8, 14), 12.5, date(2026, 12, 8)),
}

HISTORY_END = datetime(2026, 12, 14)


def _ring_between(outline, share):
    """The strip between the outline and the same outline grown by `share` of its area."""
    factor = (1 + share) ** 0.5
    strips = []
    for part in outline:
        centre = part.centroid
        larger = [
            (centre.x + (x - centre.x) * factor, centre.y + (y - centre.y) * factor)
            for x, y in part.exterior_ring.coords
        ]
        strips.append(Polygon(larger, part.exterior_ring.coords, srid=4326))
    return MultiPolygon(strips, srid=4326)


def _add_review(LakeFlag, lake):
    past_max, before, area, after = REVIEWS[lake.code]
    decided = timezone.make_aware(datetime(after.year, after.month, after.day + 1, 9, 30))
    change = (area / past_max - 1) * 100
    LakeFlag.objects.create(
        lake=lake,
        reason="area",
        text=f"Area {change:+.1f}% against its past maximum, over the limit of 5%.",
        compared_from=before,
        compared_to=after,
        area_from_ha=past_max,
        area_to_ha=area,
        suggested_level="advisory",
        opened_at=timezone.make_aware(datetime(after.year, after.month, after.day, 18, 0)),
        status="confirmed",
        decided_at=decided,
        decided_by_name="Sample officer",
        note="Compared with the August image. The growth is real.",
        is_sample=True,
    )


def add_values(apps, schema_editor):
    LakeFlag = apps.get_model("lakes", "LakeFlag")
    LakeMeasurement = apps.get_model("lakes", "LakeMeasurement")
    lakes = apps.get_model("lakes", "Lake").objects.filter(is_sample=True, code__in=SECOND_MODEL)
    for lake in lakes:
        lake.people_downstream = PEOPLE.get(lake.code)
        lake.hazard_score, lake.hazard_rank = HAZARD[lake.code]
        lake.save(update_fields=["people_downstream", "hazard_score", "hazard_rank"])
        lake.notes.update(compared_from=NOTES_COMPARED[0], compared_to=NOTES_COMPARED[1])
        share, agreement = SECOND_MODEL[lake.code]
        for result in LakeMeasurement.objects.filter(lake=lake, image__is_sample=True):
            result.agreement_percent = agreement
            result.uncertain = _ring_between(result.outline, share)
            result.save(update_fields=["agreement_percent", "uncertain"])
        if lake.code in REVIEWS:
            _add_review(LakeFlag, lake)
    later = {"is_sample": True, "acquired_at__gte": timezone.make_aware(HISTORY_END)}
    apps.get_model("lakes", "SatelliteImage").objects.filter(**later).update(mapped_at=None)


def remove_values(apps, schema_editor):
    apps.get_model("lakes", "LakeFlag").objects.filter(is_sample=True).delete()


class Migration(migrations.Migration):
    dependencies = [("lakes", "0003_reviews_weather_hazard")]

    operations = [migrations.RunPython(add_values, remove_values)]
