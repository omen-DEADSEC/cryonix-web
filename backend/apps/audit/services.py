from .models import AuditEntry


def _fit(text, field_name):
    """Cut a text to the length of its column; a long name must never stop the action."""
    length = AuditEntry._meta.get_field(field_name).max_length
    return text if len(text) <= length else f"{text[: length - 1]}…"


SYSTEM_NAME = "Cryonix"
SYSTEM_ROLE = "system"


def record(actor, category, action, target, details=None):
    """Write one audit entry. Entries are never edited or deleted. `actor` is None for what
    the system does by itself (LM-08)."""
    name = SYSTEM_NAME if actor is None else actor.full_name or actor.email or str(actor)
    return AuditEntry.objects.create(
        actor=actor,
        actor_name=_fit(name, "actor_name"),
        actor_role=SYSTEM_ROLE if actor is None else actor.role,
        category=category,
        action=_fit(action, "action"),
        target=_fit(target, "target"),
        details=details or {},
    )
