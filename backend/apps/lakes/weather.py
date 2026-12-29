"""Watch on dangerous weather (LM-08).

Once a day the forecast is read for every flagged lake: a lake at Advisory or above, or with a
flag in the review queue. Rules (decided by Abdullah, 25 Dec 2026):
- Heat wave: the highest temperature is at least 5 °C above normal on 3 days in a row, and the
  freezing level is above the lake on those days.
- Heavy rain: from a limit that is not decided yet. Empty in Settings = rain is shown only.
- Advisory goes to Watch by itself when the lake is 10% above its past maximum and dangerous
  weather is forecast. It goes back to Advisory when one of the two is gone.
- After a sudden loss of water the level stays until an officer has decided, and for 30 days
  when the officer confirms it.
- Without a forecast the level stays. Warning is never touched here.
The numbers are on the Settings page.

`settings.WEATHER_SOURCE` names a module with `forecast(lake)` and `normals(lake)`.
"""

import logging
from dataclasses import dataclass
from datetime import timedelta
from importlib import import_module

from django.conf import settings
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from apps.audit.models import AuditEntry
from apps.audit.services import record
from apps.notifications.services import lake_level_changed
from apps.system_settings.services import load_settings

from .models import Lake, LakeClimate, LakeFlag, WeatherCheck
from .services import percent_change

logger = logging.getLogger(__name__)
Level = Lake.Level
READ_AGAIN_AFTER = timedelta(hours=23, minutes=30)
KEEP_AFTER_DROP = timedelta(days=30)  # the level stays after a sudden loss of water
USABLE_FOR = timedelta(days=2)  # an older forecast says nothing about the coming days


class WeatherError(Exception):
    """No usable forecast; the level stays and the next run tries again."""


@dataclass(frozen=True)
class Forecast:
    # [{"date": "2027-07-01", "max_temp_c", "freezing_level_m", "rain_mm"}, ...]; an invented
    # forecast brings its own "normal_max_c"
    days: list
    elevation_m: float  # of the lake, for the freezing level
    source: str
    is_sample: bool = False


def get_source():
    return import_module(settings.WEATHER_SOURCE)


# ---------- is the forecast dangerous? ----------


def _longest_run(flags):
    longest = current = 0
    for flag in flags:
        current = current + 1 if flag else 0
        longest = max(longest, current)
    return longest


def _is_hot(day, elevation_m, limit_c):
    return (
        day["max_temp_c"] - day["normal_max_c"] >= limit_c and day["freezing_level_m"] > elevation_m
    )


def _judge(days, elevation_m, limits):
    """(is it dangerous, one or two sentences for the lake page)"""
    hot_days = _longest_run(_is_hot(day, elevation_m, limits.heat_above_normal_c) for day in days)
    wettest = max(day["rain_mm"] for day in days)
    freezing = max(day["freezing_level_m"] for day in days)

    reasons = []
    if hot_days >= limits.heat_days:
        reasons.append(f"Heat wave forecast for {hot_days} days.")
    if limits.heavy_rain_mm and wettest >= limits.heavy_rain_mm:
        reasons.append(f"Heavy rain forecast, up to {wettest:.0f} mm in a day.")
    summary = " ".join(reasons) or "No dangerous weather in the forecast."
    return bool(reasons), f"{summary} Freezing level up to {freezing:,.0f} m."


# ---------- reading the forecast ----------


def flagged_lakes():
    """A lake with a flag: confirmed (Advisory or above) or waiting for review."""
    waiting = Q(flags__status=LakeFlag.Status.OPEN)
    return (
        Lake.objects.filter(~Q(level=Level.BASELINE) | waiting, valley__is_pilot=True)
        .select_related("valley")
        .distinct()
        .order_by("code")
    )


def _normals(lake, source):
    """Normal temperatures are asked for once per lake and kept."""
    climate = LakeClimate.objects.filter(lake=lake).first()
    if climate is None:
        first_year, last_year, normal_max_c = source.normals(lake)
        climate = LakeClimate.objects.create(
            lake=lake, first_year=first_year, last_year=last_year, normal_max_c=normal_max_c
        )
    return climate.normal_max_c


def _read(lake, source, limits):
    forecast = source.forecast(lake)
    normals = {} if forecast.is_sample else _normals(lake, source)
    days = [{"normal_max_c": normals.get(day["date"][5:]), **day} for day in forecast.days]
    is_dangerous, text = _judge(days, forecast.elevation_m, limits)
    return {
        "days": days,
        "is_dangerous": is_dangerous,
        "text": text,
        "source": forecast.source,
        "is_sample": forecast.is_sample,
        "error": "",
    }


def _save_failure(lake, now, reason):
    """Keep the reason, but never over a forecast of the same day that did arrive."""
    WeatherCheck.objects.get_or_create(
        lake=lake,
        day=timezone.localdate(now),
        defaults={"checked_at": now, "error": reason[:300]},
    )


def check_lake(lake, source, limits, now):
    """Read the forecast of one lake and set its level. Returns the reason of a failure or None."""
    try:
        values = _read(lake, source, limits)
    except WeatherError as error:
        logger.warning("Weather for %s: %s", lake.code, error)
        reason = str(error)
    except Exception as error:  # one lake must not stop the others
        logger.exception("Weather for %s: unexpected error", lake.code)
        reason = f"Unexpected error ({type(error).__name__}). The details are in the server log."
    else:
        WeatherCheck.objects.update_or_create(
            lake=lake, day=timezone.localdate(now), defaults={"checked_at": now, **values}
        )
        reason = None
    if reason:
        _save_failure(lake, now, reason)
    apply_weather(lake, now)  # also without a forecast: the lake may have become smaller
    return reason


def is_due(now=None):
    """True when a flagged lake has no forecast of the last day. The job starts every hour, so
    a failed reading is tried again an hour later."""
    now = now or timezone.now()
    lakes = flagged_lakes()
    fresh = WeatherCheck.objects.filter(
        lake__in=lakes, error="", checked_at__gt=now - READ_AGAIN_AFTER
    )
    return fresh.values("lake").distinct().count() < lakes.count()


def check_weather(source=None, now=None):
    """The daily reading. Returns {lake code: reason of the failure or None}."""
    source = source or get_source()
    now = now or timezone.now()
    limits = load_settings()
    return {lake.code: check_lake(lake, source, limits, now) for lake in flagged_lakes()}


# ---------- the level ----------


def latest_check(lake, now=None):
    """The newest forecast that did arrive and is not too old, or None."""
    now = now or timezone.now()
    return lake.weather_checks.filter(error="", checked_at__gt=now - USABLE_FOR).first()


def _level_for(lake, check, limits):
    newest = lake.measurements.select_related("image").first()
    if newest is None:
        return lake.level
    growth = percent_change(newest.area_ha, lake.past_max_ha)
    if growth < limits.watch_growth_percent:
        return Level.ADVISORY
    if not limits.watch_needs_weather_risk:
        return Level.WATCH
    if check is None:
        return lake.level
    return Level.WATCH if check.is_dangerous else Level.ADVISORY


def _move(lake, level, why):
    """Change the level without an officer: audit entry and notification say why."""
    before = lake.get_level_display()
    lake.level = level
    lake.save(update_fields=["level"])
    record(
        None,
        AuditEntry.Category.LEVELS,
        "Raised lake to Watch" if level == Level.WATCH else "Watch ended",
        f"{lake.code} · {lake.name}: {before} → {lake.get_level_display()}",
        {"why": why},
    )
    lake_level_changed(lake, why)


def _dropped(lake, now):
    """The lake lost much of its water a short time ago: an officer has not looked at it yet,
    or confirmed it. A smaller area does not mean less danger then."""
    flag = lake.flags.exclude(status=LakeFlag.Status.WITHDRAWN).first()
    if flag is None or flag.reason != LakeFlag.Reason.DROP:
        return False
    if flag.status == LakeFlag.Status.CONFIRMED:
        return flag.decided_at > now - KEEP_AFTER_DROP
    return flag.status == LakeFlag.Status.OPEN


@transaction.atomic
def apply_weather(lake, now=None):
    """Move the lake between Advisory and Watch. Both need a confirmed flag already."""
    lake = Lake.objects.select_for_update(of=("self",)).select_related("valley").get(pk=lake.pk)
    if lake.level not in (Level.ADVISORY, Level.WATCH) or _dropped(lake, now or timezone.now()):
        return
    check = latest_check(lake, now)
    level = _level_for(lake, check, load_settings())
    if level != lake.level:
        why = check.text if check else "The growth limit for Watch decides without the weather."
        _move(lake, level, why)


@transaction.atomic
def end_watch(valley):
    """A valley that is switched off gets no forecast any more, so its lakes cannot stay at
    Watch. The daily job raises them again when the valley is back."""
    lakes = Lake.objects.select_for_update(of=("self",)).select_related("valley")
    for lake in lakes.filter(valley=valley, level=Level.WATCH):
        _move(lake, Level.ADVISORY, "The valley was switched off in Settings.")


# ---------- the card on the lake page ----------


def weather_card(lake, now=None):
    """The newest forecast for the lake page, and why the last reading failed if it did."""
    newest = lake.weather_checks.first()
    if newest is None:
        return None
    check = latest_check(lake, now)
    return {
        "error": newest.error,
        "checked_at": check.checked_at if check else newest.checked_at,
        "text": check.text if check else "",
        "is_dangerous": check.is_dangerous if check else False,
        "days": check.days if check else [],
        "source": check.source if check else "",
        "is_sample": check.is_sample if check else False,
    }
