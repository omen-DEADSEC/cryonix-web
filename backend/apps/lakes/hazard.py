"""Hazard score of a lake and the ranking of a valley (LM-10).

Five factors with up to 20 points each: size, growth, dam type, slope above the lake, and
people downstream (decided by Abdullah, 25 Dec 2026). 100 is the most dangerous. What is not
known yet counts as half, because "not known" does not mean "safe".

FULL_SIZE_HA, FULL_GROWTH_PERCENT, FULL_PEOPLE and DAM_SHARE are working values of the team,
not taken from a published method.
"""

from dataclasses import dataclass

from .models import Lake, LakeNote

FACTOR_POINTS = 20
FULL_SIZE_HA = 20  # 0.2 km2 or more: all points
FULL_GROWTH_PERCENT = 20  # this far above the past maximum or more: all points
FULL_PEOPLE = 1000
UNKNOWN = 0.5

# Share of the points by the kind of dam: loose moraine and ice fail most easily
DAM_SHARE = {"moraine": 1, "ice": 0.75, "bedrock": 0.25}
SLOPE_SHARE = {
    LakeNote.State.NORMAL: 0,
    LakeNote.State.STABLE: 0,
    LakeNote.State.CHANGED: 1,
    LakeNote.State.MOVING: 1,
}


@dataclass(frozen=True)
class Factor:
    key: str
    name: str
    value: str
    points: int


def _factor(key, name, value, share):
    return Factor(key, name, value, round(min(max(share, 0), 1) * FACTOR_POINTS))


def _dam_share(dam_type):
    text = dam_type.lower()
    return next((share for word, share in DAM_SHARE.items() if word in text), UNKNOWN)


def _slope_factor(note):
    if note is None:
        return _factor("slope", "Slope above the lake", "Not known yet", UNKNOWN)
    share = SLOPE_SHARE[note.state]
    return _factor("slope", "Slope above the lake", note.get_state_display(), share)


def _people_factor(people):
    if people is None:
        return _factor("people", "People downstream", "Not known yet", UNKNOWN)
    return _factor("people", "People downstream", f"{people:,}", people / FULL_PEOPLE)


def hazard_factors(lake, area_ha):
    """The factors behind the score of a lake with this newest area, in a fixed order."""
    growth = (area_ha / lake.past_max_ha - 1) * 100
    slope = next((n for n in lake.notes.all() if n.subject == LakeNote.Subject.SLOPE), None)
    return [
        _factor("size", "Lake size", f"{area_ha / 100:.3f} km²", area_ha / FULL_SIZE_HA),
        _factor(
            "growth",
            "Growth",
            f"{growth:+.1f}% against its past maximum",
            growth / FULL_GROWTH_PERCENT,
        ),
        _factor("dam", "Dam type", lake.dam_type, _dam_share(lake.dam_type)),
        _slope_factor(slope),
        _people_factor(lake.people_downstream),
    ]


def rank_valley(valley):
    """Work out score and rank of every lake with a result; the others come last."""
    lakes = list(Lake.objects.filter(valley=valley).prefetch_related("notes"))
    newest = dict(
        Lake.objects.filter(valley=valley, measurements__isnull=False)
        .order_by("pk", "-measurements__image__acquired_at")
        .distinct("pk")
        .values_list("pk", "measurements__area_ha")
    )
    for lake in lakes:
        area = newest.get(lake.pk)
        factors = hazard_factors(lake, area) if area is not None else []
        lake.hazard_score = sum(factor.points for factor in factors)
    lakes.sort(key=lambda lake: (-lake.hazard_score, -newest.get(lake.pk, 0), lake.code))
    for rank, lake in enumerate(lakes, start=1):
        lake.hazard_rank = rank
    Lake.objects.bulk_update(lakes, ["hazard_score", "hazard_rank"])
