"""The lakes above a village in simple words, without technical data (CA-08)."""

from datetime import timedelta

from django.utils import timezone

from apps.lakes.models import Lake
from apps.lakes.reviews import waiting_for_review
from apps.monitoring import services
from apps.monitoring.sample_data import LEVELS

OLD_RESULT = timedelta(days=365)  # an older picture says nothing about the lake of today
GROWING_PERCENT = 1  # in 30 days; less is within the accuracy of the outline

LEVEL_NAMES = {
    "baseline": "Normal",
    "advisory": "Advisory",
    "watch": "Watch",
    "warning": "Warning",
}
LEVEL_TEXTS = {
    "advisory": "Higher than its past maximum. It is being watched.",
    "watch": "Higher than its past maximum, and the weather can make it grow.",
    "warning": "Dangerous. Follow the alerts for your village.",
}
# Raised for another reason than its size: its surroundings moved, or it lost much of its water
SMALLER_LAKE_TEXTS = {
    "advisory": "It has changed. It is being watched.",
    "watch": "It has changed, and the weather can make it dangerous.",
}
CHECKED_NAME = "Being checked"
WAITS_TEXT = "It has changed. The authorities are checking it."
CHECKED_TEXT = "Levels are checked at every satellite pass, about every 5 days."


def _words_of(lake, waiting):
    """(level name, text). A lake at Baseline that waits for a review is never called normal."""
    level = lake["level"]
    if level in LEVEL_TEXTS:
        is_large = lake["area_change_percent"] >= 0
        texts = LEVEL_TEXTS if is_large else {**LEVEL_TEXTS, **SMALLER_LAKE_TEXTS}
        return LEVEL_NAMES[level], texts[level]
    if lake["code"] in waiting:
        return CHECKED_NAME, WAITS_TEXT
    growth = lake["growth_30_days_percent"] or 0
    if growth >= GROWING_PERCENT:
        return LEVEL_NAMES[level], "Growing slowly."
    if growth <= -GROWING_PERCENT:
        return LEVEL_NAMES[level], "Getting smaller."
    return LEVEL_NAMES[level], "No change."


def village_lakes(village):
    """The lakes whose water reaches this village first. When none is known, the lakes of the
    whole valley; `is_directly_above` tells the difference. The most dangerous one is first.
    A lake without a result of the last year is left out: "Normal" could be wrong by now."""
    since = timezone.now() - OLD_RESULT
    valley_lakes = [
        lake for lake in services.lakes(village.valley.name) if lake["last_pass_at"] >= since
    ]
    codes = set(
        Lake.objects.filter(valley=village.valley, first_village=village.name).values_list(
            "code", flat=True
        )
    )
    above = [lake for lake in valley_lakes if lake["code"] in codes]
    lakes = sorted(
        above or valley_lakes,
        key=lambda lake: (-LEVELS.index(lake["level"]), lake["hazard_rank"]),
    )
    waiting = waiting_for_review(village.valley.name)
    rows = []
    for lake in lakes:
        level_name, text = _words_of(lake, waiting)
        rows.append(
            {
                "name": lake["name"],
                "level": lake["level"],
                "level_name": level_name,
                "text": text,
                "updated_at": lake["last_pass_at"],
                "is_directly_above": bool(above),
            }
        )
    return rows
