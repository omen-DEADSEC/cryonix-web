"""The review queue and the officer's decision (LM-07).

Confirm sets the suggested level (Advisory, or Baseline when the danger has gone); a confirmed
danger never lowers a lake that is already higher. Reject keeps the level. Both need a note, and both are saved with user and time on the flag and in
the audit log.
"""

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.audit.models import AuditEntry
from apps.audit.services import record
from apps.notifications.services import lake_flag_confirmed, lake_level_changed
from apps.system_settings.services import load_settings

from .agreement import needs_review
from .models import Lake, LakeFlag
from .services import image_with_outline, percent_change
from .weather import apply_weather

PASSES_LOOKED_AT = 3


class ReviewError(Exception):
    """The decision cannot be saved; the text is for the officer."""


def _shows_reason(flag, result, limit):
    if flag.reason == LakeFlag.Reason.DROP:
        lost = percent_change(result.area_ha, flag.area_from_ha)
        return lost <= -settings.LAKE_SUDDEN_DROP_PERCENT
    change = percent_change(result.area_ha, flag.lake.past_max_ha)
    return change >= limit if flag.reason == LakeFlag.Reason.AREA else change < 0


def _passes_seen(flag, results, limit):
    """ "2 of 3": in how many of the last passes the reason was seen. None when the reason is
    not the area."""
    if flag.reason == LakeFlag.Reason.SURROUNDINGS:
        return None
    seen = sum(_shows_reason(flag, result, limit) for result in results)
    return {"seen": seen, "of": len(results)}


def _flag_row(flag, limit):
    lake = flag.lake
    results = list(lake.measurements.select_related("image")[:PASSES_LOOKED_AT])
    newest = results[0]
    return {
        "id": flag.pk,
        "lake": lake.code,
        "lake_name": lake.name,
        "valley": lake.valley.name,
        "level": lake.level,
        "reason": flag.reason,
        "reason_name": flag.reason_names,
        "text": flag.text,
        "compared_from": flag.compared_from,
        "compared_to": flag.compared_to,
        "area_from_ha": flag.area_from_ha,
        "area_to_ha": flag.area_to_ha,
        "suggested_level": flag.suggested_level,
        "confirmed_level": _confirmed_level(lake, flag),
        "opened_at": flag.opened_at,
        "agreement_percent": newest.agreement_percent,
        "needs_review": needs_review(newest.agreement_percent),
        "passes": _passes_seen(flag, results, limit),
        "image": image_with_outline(newest),
        "is_sample": flag.is_sample,
    }


def review_queue(valleys):
    """Open flags of these valleys: the most dangerous lake first."""
    flags = (
        LakeFlag.objects.filter(status=LakeFlag.Status.OPEN, lake__valley__in=valleys)
        .select_related("lake__valley")
        .order_by("-lake__hazard_score", "lake__code")
    )
    limit = load_settings().advisory_growth_percent
    return [_flag_row(flag, limit) for flag in flags]


def waiting_for_review(valley_name):
    """{lake code: why} for the open flags of a valley, for the Overview (DR-01)."""
    flags = LakeFlag.objects.filter(status=LakeFlag.Status.OPEN, lake__valley__name=valley_name)
    return {flag.lake.code: flag.reason_names for flag in flags.select_related("lake")}


def count_waiting(valleys):
    return LakeFlag.objects.filter(status=LakeFlag.Status.OPEN, lake__valley__in=valleys).count()


def open_flag(lake):
    """The flag that waits for a decision, for the lake page, or None."""
    flag = lake.flags.filter(status=LakeFlag.Status.OPEN).first()
    if flag is None:
        return None
    return {
        "id": flag.pk,
        "reason_name": flag.reason_names,
        "text": flag.text,
        "suggested_level": flag.suggested_level,
    }


def past_reviews(lake):
    """The decisions on a lake, newest first, for its page."""
    decided = (LakeFlag.Status.CONFIRMED, LakeFlag.Status.REJECTED)
    return [
        {
            "id": flag.pk,
            "status": flag.status,
            "status_name": flag.get_status_display(),
            "reason_name": flag.reason_names,
            "suggested_level": flag.suggested_level,
            "decided_at": flag.decided_at,
            "decided_by": flag.decided_by_name,
            "note": flag.note,
        }
        for flag in lake.flags.filter(status__in=decided).order_by("-decided_at")
    ]


def _confirmed_level(lake, flag):
    """The suggested level. Confirming a danger never lowers a lake that is already higher;
    only a flag that says the danger has gone does."""
    if flag.reason == LakeFlag.Reason.CLEARED:
        return flag.suggested_level
    return max(lake.level, flag.suggested_level, key=Lake.Level.values.index)


@transaction.atomic
def decide(flag_id, user, confirm, note):
    """Save the officer's decision. Returns the lake.

    The rows are locked: when two officers decide at the same moment, the second one is told
    that the flag is already reviewed."""
    flag = LakeFlag.objects.select_for_update().get(pk=flag_id)
    if flag.status != LakeFlag.Status.OPEN:
        by = f" by {flag.decided_by_name}" if flag.decided_by_name else ""
        raise ReviewError(f"This flag is already closed{by}: {flag.get_status_display()}.")
    lake = (
        Lake.objects.select_for_update(of=("self",)).select_related("valley").get(pk=flag.lake_id)
    )

    flag.status = LakeFlag.Status.CONFIRMED if confirm else LakeFlag.Status.REJECTED
    flag.decided_at = timezone.now()
    flag.decided_by = user
    flag.decided_by_name = (user.full_name or user.email)[:150]
    flag.note = note
    flag.save()

    before, before_name = lake.level, lake.get_level_display()
    if confirm:
        lake.level = _confirmed_level(lake, flag)
        lake.save(update_fields=["level"])
    record(
        user,
        AuditEntry.Category.LEVELS,
        "Confirmed flagged lake" if confirm else "Rejected flagged lake",
        f"{lake.code} · {lake.name}: {before_name} → {lake.get_level_display()}",
        {"flag": flag.pk, "reason": flag.reason_names, "text": flag.text, "note": note},
    )
    if confirm:
        if lake.level == before:
            lake_flag_confirmed(lake, flag.reason_names)
        else:
            lake_level_changed(lake, f"{flag.reason_names}. Confirmed by an officer.")
        apply_weather(lake)
        lake.refresh_from_db(fields=["level"])
    return lake
