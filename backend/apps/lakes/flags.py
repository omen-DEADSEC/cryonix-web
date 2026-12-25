"""Flags for lakes that need a decision (LM-06).

The daily job calls `flag_lakes` after the images are mapped. A flag never changes a level;
that happens only when an officer confirms it (reviews.py).

Rules (decided by Abdullah, 25 Dec 2026):
- A lake at Baseline is flagged when its area is above its past maximum by the Advisory limit
  of the Settings page, or when its glacier, slope or dam moves or has changed. Suggested
  level: Advisory. Watch is never suggested; it follows from the weather (weather.py).
- A lake at Advisory or Watch is flagged when the reason for it has gone: its area is below
  the past maximum again, or nothing moves around it any more. Suggested level: Baseline.
- A lake has one open flag at most. A newer result updates it, or withdraws it when the reason
  is no longer seen.
- What an officer decided is not asked again for the same finding: a rejected area comes back
  when the lake has grown by the limit again, a change of the surroundings when it is newer,
  and a refused return to Baseline after 30 days.
Warning is not touched here; it comes from the instruments in the valley.
"""

from dataclasses import dataclass
from datetime import date, timedelta

from django.db import transaction
from django.utils import timezone

from apps.notifications.services import lake_waits_for_review
from apps.system_settings.services import load_settings

from .models import Lake, LakeFlag, LakeNote
from .services import percent_change

Level = Lake.Level
Reason = LakeFlag.Reason
Status = LakeFlag.Status

ALARMING = (LakeNote.State.MOVING, LakeNote.State.CHANGED)
ASK_AGAIN_AFTER = timedelta(days=30)  # after an officer kept a lake at Advisory


@dataclass(frozen=True)
class Finding:
    reason: str
    text: str
    compared_from: date
    compared_to: date
    suggested_level: str
    area_from_ha: float | None = None
    area_to_ha: float | None = None


def _day(measurement):
    return timezone.localdate(measurement.image.acquired_at)


def _results(lake):
    """The results of the lake without their shapes, newest first."""
    return list(lake.measurements.select_related("image").defer("outline", "uncertain"))


def _day_of_past_maximum(results, past_max_ha):
    """The day of the largest result that is not above the past maximum."""
    before = [result for result in reversed(results) if result.area_ha <= past_max_ha]
    return _day(max(before, key=lambda result: result.area_ha, default=results[-1]))


def _area_finding(lake, results, suggested_level, reason, words):
    newest = results[0]
    change = percent_change(newest.area_ha, lake.past_max_ha)
    return Finding(
        reason=reason,
        text=f"Area {change:+.1f}% against its past maximum, {words}"[:300],
        compared_from=_day_of_past_maximum(results, lake.past_max_ha),
        compared_to=_day(newest),
        suggested_level=suggested_level,
        area_from_ha=lake.past_max_ha,
        area_to_ha=newest.area_ha,
    )


def _alarming_notes(lake):
    return [note for note in lake.notes.all() if note.state in ALARMING]


def _describe(notes):
    return "; ".join(f"{note.get_subject_display()}: {note.text}" for note in notes)


def _last_decision(lake, **filters):
    """The newest flag of the lake that an officer decided."""
    decided = (Status.CONFIRMED, Status.REJECTED)
    return lake.flags.filter(status__in=decided, **filters).first()


# ---------- a lake at Baseline ----------


def _area_flag(lake, results, limit):
    if percent_change(results[0].area_ha, lake.past_max_ha) < limit:
        return None
    last = _last_decision(lake)
    if last and last.status == Status.REJECTED and last.reason == Reason.AREA:
        if percent_change(results[0].area_ha, last.area_to_ha) < limit:
            return None  # not grown by the limit again since an officer rejected it
    return _area_finding(lake, results, Level.ADVISORY, Reason.AREA, f"over the limit of {limit}%.")


def _surroundings_flag(lake):
    """Only changes that are newer than the last decision: the officer saw the older ones."""
    last = _last_decision(lake)
    notes = [
        note
        for note in _alarming_notes(lake)
        if note.compared_to and (last is None or note.compared_to > last.compared_to)
    ]
    if not notes:
        return None
    newest = max(notes, key=lambda note: note.compared_to)
    return Finding(
        reason=Reason.SURROUNDINGS,
        text=_describe(notes)[:300],
        compared_from=newest.compared_from or newest.compared_to,
        compared_to=newest.compared_to,
        suggested_level=Level.ADVISORY,
    )


# ---------- a lake at Advisory or Watch ----------


def _cleared_flag(lake, results):
    """The reason why the lake was raised has gone."""
    raised = _last_decision(lake, status=Status.CONFIRMED, suggested_level=Level.ADVISORY)
    notes = _alarming_notes(lake)
    if raised and raised.reason == Reason.SURROUNDINGS:
        gone, words = not notes, "and no change around it any more."
    else:
        gone, words = results[0].area_ha < lake.past_max_ha, "so it is below it again."
    if not gone:
        return None
    last = _last_decision(lake)
    if last and last.status == Status.REJECTED and last.reason == Reason.CLEARED:
        if _day(results[0]) < last.compared_to + ASK_AGAIN_AFTER:
            return None
    if notes:
        words = f"{words} Still noted: {_describe(notes)}"
    return _area_finding(lake, results, Level.BASELINE, Reason.CLEARED, words)


def find(lake, limit):
    """What an officer should look at now, or None."""
    results = _results(lake)
    if not results:
        return None
    if lake.level == Level.BASELINE:
        return _area_flag(lake, results, limit) or _surroundings_flag(lake)
    if lake.level in (Level.ADVISORY, Level.WATCH):
        return _cleared_flag(lake, results)
    return None


def _withdraw(flag, now):
    flag.status, flag.decided_at = Status.WITHDRAWN, now
    flag.note = "The newest result no longer shows this."
    flag.save(update_fields=["status", "decided_at", "note"])


@transaction.atomic
def check_lake(lake, limit, now):
    """Open, update or withdraw the flag of one lake. Returns a newly opened flag or None."""
    finding = find(lake, limit)
    opened = LakeFlag.objects.select_for_update().filter(lake=lake, status=Status.OPEN).first()
    if opened and (finding is None or finding.reason != opened.reason):
        _withdraw(opened, now)
        opened = None
    if finding is None:
        return None
    values = vars(finding)
    if opened:
        LakeFlag.objects.filter(pk=opened.pk).update(**values)
        return None
    flag = LakeFlag.objects.create(lake=lake, opened_at=now, is_sample=lake.is_sample, **values)
    lake_waits_for_review(lake, f"{flag.get_reason_display()}. {flag.text}"[:250])
    return flag


def flag_lakes(now=None):
    """Check every lake of the monitored valleys. Returns the newly opened flags."""
    now = now or timezone.now()
    limit = load_settings().advisory_growth_percent
    lakes = Lake.objects.filter(valley__is_pilot=True).select_related("valley")
    flags = [check_lake(lake, limit, now) for lake in lakes.prefetch_related("notes")]
    return [flag for flag in flags if flag]
