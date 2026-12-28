"""The lakes above a village in simple words, without technical data (CA-08)."""

from apps.lakes.models import Lake
from apps.monitoring import services
from apps.monitoring.sample_data import LEVELS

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
CHECKED_TEXT = "Levels are checked at every satellite pass, about every 5 days."


def _text_of(lake):
    if lake["level"] in LEVEL_TEXTS:
        return LEVEL_TEXTS[lake["level"]]
    growth = lake["growth_30_days_percent"]
    return "Growing slowly." if growth and growth >= GROWING_PERCENT else "No change."


def village_lakes(village):
    """The lakes whose water reaches this village first. When none is known, the lakes of the
    whole valley; `is_directly_above` tells the difference. The most dangerous one is first."""
    valley_lakes = services.lakes(village.valley.name)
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
    return [
        {
            "name": lake["name"],
            "level": lake["level"],
            "level_name": LEVEL_NAMES[lake["level"]],
            "text": _text_of(lake),
            "updated_at": lake["last_pass_at"],
            "is_directly_above": bool(above),
        }
        for lake in lakes
    ]
