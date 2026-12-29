"""Flags for lakes that need a decision (LM-06).

The daily job calls `flag_lakes` after the images are mapped. A flag never changes a level;
that happens only when an officer confirms it (reviews.py).

Rules (decided by Abdullah, 25 Dec 2026):
- A lake at Baseline is flagged when its area is above its past maximum by the Advisory limit
  of the Settings page, or when its glacier, slope or dam moves or has changed. Suggested
  level: Advisory. Watch is never suggested; it follows from the weather (weather.py).
- A lake at Advisory or Watch is flagged when the reason for it has gone: its area is below
  the past maximum again, or nothing moves around it any more. Suggested level: Baseline. A
  lake that is as large as its past maximum is never suggested for Baseline.
- A lake at any level is flagged when it lost much of its water within 30 days
  (LAKE_SUDDEN_DROP_PERCENT): it may have burst, or the image is wrong. This comes first, and
  it waits until the water is back or an officer decides, however long that takes.
- A lake has one open flag at most, and it names every reason. A newer result updates it, or
  withdraws it when the reason is no longer seen.
- What an officer decided is not asked again for the same finding. Each reason is compared with
  its own last decision, so a rejected area never hides a moving slope: a rejected area comes
  back when the lake has grown by the limit again, a change of the surroundings when it is
  newer, a loss of water when the lake loses as much again, and a refused return to Baseline
  after 30 days.
Warning comes from the instruments in the valley; it is not lowered here.
"""

from dataclasses import dataclass, replace
from datetime import date, timedelta

from django.conf import settings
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
DROP_WINDOW = timedelta(days=30)


@dataclass(frozen=True)
class Finding:
    reason: str
    text: str
    compared_from: date
    compared_to: date
    suggested_level: str
    reasons: dict  # every reason with the day it was seen last, as in LakeFlag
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
        reasons={reason.value: _day(newest).isoformat()},
        area_from_ha=lake.past_max_ha,
        area_to_ha=newest.area_ha,
    )


def _alarming_notes(lake):
    return [note for note in lake.notes.all() if note.state in ALARMING]


def _describe(notes):
    return "; ".join(f"{note.get_subject_display()}: {note.text}" for note in notes)


def _last_decision(lake, reason=None, **filters):
    """The newest flag of the lake that an officer decided, about this reason if one is given."""
    decided = lake.flags.filter(status__in=(Status.CONFIRMED, Status.REJECTED), **filters)
    return decided.filter(reasons__has_key=reason).first() if reason else decided.first()


def _day_of(flag, reason):
    return date.fromisoformat(flag.reasons[reason])


def _join(findings):
    """One finding with every reason; the first one is the main reason."""
    findings = [finding for finding in findings if finding]
    if len(findings) < 2:
        return findings[0] if findings else None
    return replace(
        findings[0],
        text=" ".join(finding.text for finding in findings)[:300],
        reasons={name: day for finding in findings for name, day in finding.reasons.items()},
    )


# ---------- a lake at any level ----------


def _drop_flag(lake, results, opened):
    """The lake lost much of its water. Results before the last decision about it are done.

    An open flag keeps comparing with the lake as it was before the loss, so it stays until the
    water is back or an officer decides. The result before the newest one always counts: after
    a month of cloud it is older than the window."""
    newest = results[0]
    start = min(_day(newest) - DROP_WINDOW, _day(results[:2][-1]))
    if opened and opened.reason == Reason.DROP:
        start = min(start, opened.compared_from)
    last = _last_decision(lake, Reason.DROP)
    if last:
        start = max(start, _day_of(last, Reason.DROP))
    window = [result for result in results if _day(result) >= start]
    largest = max(window, key=lambda result: result.area_ha)
    change = percent_change(newest.area_ha, largest.area_ha)
    if change is None or change > -settings.LAKE_SUDDEN_DROP_PERCENT:
        return None
    seen = f"{abs(change):.0f}% smaller than on" if newest.area_ha else "No water seen since"
    return Finding(
        reason=Reason.DROP,
        text=f"{seen} {_day(largest):%d %b %Y}. The lake may have burst, or the image is wrong.",
        compared_from=_day(largest),
        compared_to=_day(newest),
        suggested_level=Level.ADVISORY,
        reasons={Reason.DROP.value: _day(newest).isoformat()},
        area_from_ha=largest.area_ha,
        area_to_ha=newest.area_ha,
    )


# ---------- a lake at Baseline ----------


def _area_flag(lake, results, limit):
    if percent_change(results[0].area_ha, lake.past_max_ha) < limit:
        return None
    last = _last_decision(lake, Reason.AREA)
    if last and last.status == Status.REJECTED:
        if percent_change(results[0].area_ha, last.area_to_ha) < limit:
            return None  # not grown by the limit again since an officer rejected it
    return _area_finding(lake, results, Level.ADVISORY, Reason.AREA, f"over the limit of {limit}%.")


def _surroundings_flag(lake):
    """Only changes that are newer than the last decision about them."""
    last = _last_decision(lake, Reason.SURROUNDINGS)
    decided = _day_of(last, Reason.SURROUNDINGS) if last else date.min
    notes = [n for n in _alarming_notes(lake) if n.compared_to and n.compared_to > decided]
    if not notes:
        return None
    newest = max(notes, key=lambda note: note.compared_to)
    return Finding(
        reason=Reason.SURROUNDINGS,
        text=_describe(notes)[:300],
        compared_from=newest.compared_from or newest.compared_to,
        compared_to=newest.compared_to,
        suggested_level=Level.ADVISORY,
        reasons={Reason.SURROUNDINGS.value: newest.compared_to.isoformat()},
    )


# ---------- a lake at Advisory or Watch ----------


def _still_there(reasons, lake, newest, notes, decided_at):
    """Whether the lake must stay raised: one of its reasons is still seen, or it is as large
    as its past maximum, whatever the first reason was."""
    return (
        newest.area_ha >= lake.past_max_ha
        or (Reason.SURROUNDINGS in reasons and bool(notes))
        or (Reason.DROP in reasons and newest.image.acquired_at < decided_at + ASK_AGAIN_AFTER)
    )


def _cleared_flag(lake, results):
    """The reason why the lake was raised has gone."""
    newest, notes = results[0], _alarming_notes(lake)
    raised = _last_decision(lake, status=Status.CONFIRMED, suggested_level=Level.ADVISORY)
    reasons = raised.reasons if raised else {Reason.AREA.value: None}
    if _still_there(reasons, lake, newest, notes, raised and raised.decided_at):
        return None
    last = _last_decision(lake, Reason.CLEARED)
    if last and last.status == Status.REJECTED:
        if _day(newest) < _day_of(last, Reason.CLEARED) + ASK_AGAIN_AFTER:
            return None
    words = (
        "so it is below it again."
        if Reason.AREA in reasons
        else "and no change around it any more."
    )
    finding = _area_finding(lake, results, Level.BASELINE, Reason.CLEARED, words)
    dated = [note.compared_to for note in notes if note.compared_to]
    if not dated:
        return finding
    # The officer decides about these too
    seen = {Reason.SURROUNDINGS.value: max(dated).isoformat()}
    text = f"{finding.text} Still noted: {_describe(notes)}"[:300]
    return replace(finding, text=text, reasons={**finding.reasons, **seen})


def find(lake, limit, opened=None):
    """What an officer should look at now, or None. `opened`: the flag that waits already."""
    results = _results(lake)
    if not results:
        return None
    drop = _drop_flag(lake, results, opened)
    if lake.level == Level.BASELINE:
        return _join([drop, _area_flag(lake, results, limit), _surroundings_flag(lake)])
    if drop or lake.level == Level.WARNING:
        return drop
    return _cleared_flag(lake, results)


def _withdraw(flag, now):
    flag.status, flag.decided_at = Status.WITHDRAWN, now
    flag.note = "The newest result no longer shows this."
    flag.save(update_fields=["status", "decided_at", "note"])


def _tell(lake, flag):
    lake_waits_for_review(lake, f"{flag.reason_names}. {flag.text}"[:250])


@transaction.atomic
def check_lake(lake, limit, now):
    """Open, update or withdraw the flag of one lake. Returns a newly opened flag or None."""
    opened = LakeFlag.objects.select_for_update().filter(lake=lake, status=Status.OPEN).first()
    finding = find(lake, limit, opened)
    if opened and (finding is None or finding.reason != opened.reason):
        _withdraw(opened, now)
        opened = None
    if finding is None:
        return None
    values = vars(finding)
    if opened:
        LakeFlag.objects.filter(pk=opened.pk).update(**values)
        if finding.reasons.keys() - opened.reasons.keys():  # one more reason: tell them again
            _tell(lake, LakeFlag(**values))
        return None
    flag = LakeFlag.objects.create(lake=lake, opened_at=now, is_sample=lake.is_sample, **values)
    _tell(lake, flag)
    return flag


def flag_lakes(now=None):
    """Check every lake of the monitored valleys. Returns the newly opened flags."""
    now = now or timezone.now()
    limit = load_settings().advisory_growth_percent
    lakes = Lake.objects.filter(valley__is_pilot=True).select_related("valley")
    flags = [check_lake(lake, limit, now) for lake in lakes.prefetch_related("notes")]
    return [flag for flag in flags if flag]
