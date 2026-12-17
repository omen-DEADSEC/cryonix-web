from django.contrib import admin

from .models import AuditEntry


@admin.register(AuditEntry)
class AuditEntryAdmin(admin.ModelAdmin):
    """Read-only: audit entries are never changed or deleted by hand."""

    list_display = ("created_at", "actor_name", "actor_role", "category", "action", "target")
    list_filter = ("category", "is_sample")
    search_fields = ("actor_name", "action", "target")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
