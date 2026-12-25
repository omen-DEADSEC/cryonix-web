"""Changes made in the Django admin go to the audit log too (AC-10)."""

from .models import AuditEntry
from .services import record


class AuditedAdminMixin:
    """Put before ModelAdmin. Uses the hooks where Django writes its own admin history."""

    audit_category = AuditEntry.Category.SETTINGS

    def _audit(self, request, verb, obj, details=None):
        target = f"{obj._meta.verbose_name}: {obj}"
        record(request.user, self.audit_category, f"{verb} in Django admin", target, details)

    def log_addition(self, request, obj, message):
        self._audit(request, "Added", obj)
        return super().log_addition(request, obj, message)

    def log_change(self, request, obj, message):
        self._audit(request, "Changed", obj, {"change": message} if message else None)
        return super().log_change(request, obj, message)

    def log_deletions(self, request, queryset):
        for obj in queryset:
            self._audit(request, "Deleted", obj)
        return super().log_deletions(request, queryset)
