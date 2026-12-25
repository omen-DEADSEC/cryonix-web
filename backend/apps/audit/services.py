from .models import AuditEntry


def _fit(text, field_name):
    """Cut a text to the length of its column; a long name must never stop the action."""
    length = AuditEntry._meta.get_field(field_name).max_length
    return text if len(text) <= length else f"{text[: length - 1]}…"


def record(actor, category, action, target, details=None):
    """Write one audit entry. Entries are never edited or deleted."""
    return AuditEntry.objects.create(
        actor=actor,
        actor_name=_fit(actor.full_name or actor.email or str(actor), "actor_name"),
        actor_role=actor.role,
        category=category,
        action=_fit(action, "action"),
        target=_fit(target, "target"),
        details=details or {},
    )
