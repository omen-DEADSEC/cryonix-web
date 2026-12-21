from .models import AuditEntry


def record(actor, category, action, target, details=None):
    """Write one audit entry. Entries are never edited or deleted."""
    return AuditEntry.objects.create(
        actor=actor,
        actor_name=actor.full_name or actor.email or str(actor),
        actor_role=actor.role,
        category=category,
        action=action,
        target=target,
        details=details or {},
    )
