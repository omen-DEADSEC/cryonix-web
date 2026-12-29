"""Save settings and write one audit entry per changed value (DR-05)."""

from django.db import transaction

from apps.audit.models import AuditEntry
from apps.audit.services import record
from apps.lakes.weather import end_watch
from apps.places.models import Valley

THRESHOLD = "Changed threshold"
INTERVAL = "Changed interval"
TEMPLATE = "Changed message template"
CHANNEL = "Changed alert channel"

# field -> (audit action, what the value is called, unit)
LABELS = {
    "advisory_growth_percent": (THRESHOLD, "Advisory", "%"),
    "watch_growth_percent": (THRESHOLD, "Watch", "%"),
    "watch_needs_weather_risk": (THRESHOLD, "Watch needs weather risk", ""),
    "heat_above_normal_c": (THRESHOLD, "Heat wave above normal", " °C"),
    "heat_days": (THRESHOLD, "Heat wave", " days"),
    "heavy_rain_mm": (THRESHOLD, "Heavy rain", " mm"),
    "shelter_filling_percent": (THRESHOLD, "Shelter filling", "%"),
    "node_report_minutes": (INTERVAL, "Node report", " min"),
    "node_silent_after_missed": (INTERVAL, "Silent after missed reports", ""),
    "satellite_check_hours": (INTERVAL, "Satellite check", " h"),
    "watch_message": (TEMPLATE, "Watch", ""),
    "warning_message": (TEMPLATE, "Warning", ""),
    "all_clear_message": (TEMPLATE, "All clear", ""),
    "lora_enabled": (CHANNEL, "LoRa mesh", ""),
    "app_enabled": (CHANNEL, "Mobile app", ""),
    "cell_broadcast_enabled": (CHANNEL, "Cell broadcast and robocall", ""),
}


def _show(value, unit):
    if isinstance(value, bool):
        return "on" if value else "off"
    if value is None:
        return "not set"
    return f"{value}{unit}"


@transaction.atomic
def save_settings(settings, data, user):
    """Apply checked values; return the audit entries written (one per changed value)."""
    entries = []
    changed_fields = []

    for field, new in data.items():
        if field == "active_valleys":
            continue
        old = getattr(settings, field)
        if old == new:
            continue
        action, name, unit = LABELS[field]
        target = (
            name
            if field.endswith("_message")
            else f"{name}: {_show(old, unit)} → {_show(new, unit)}"
        )
        setattr(settings, field, new)
        changed_fields.append(field)
        entries.append(
            record(
                user,
                AuditEntry.Category.SETTINGS,
                action,
                target,
                {"field": field, "old": old, "new": new},
            )
        )

    if changed_fields:
        settings.save(update_fields=[*changed_fields, "updated_at"])

    if "active_valleys" in data:
        entries += _save_active_valleys({valley.pk for valley in data["active_valleys"]}, user)
    return entries


def _save_active_valleys(active_ids, user):
    entries = []
    for valley in Valley.objects.order_by("name"):
        active = valley.pk in active_ids
        if valley.is_pilot == active:
            continue
        valley.is_pilot = active
        valley.save(update_fields=["is_pilot"])
        if not active:
            end_watch(valley)
        action = "Turned valley on" if active else "Turned valley off"
        entries.append(
            record(
                user,
                AuditEntry.Category.SETTINGS,
                action,
                f"{valley.name} valley",
                {"valley": valley.pk, "active": active},
            )
        )
    return entries
