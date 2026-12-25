from django.contrib import admin

from apps.audit.admin_log import AuditedAdminMixin
from apps.audit.models import AuditEntry

from .models import Organisation


@admin.register(Organisation)
class OrganisationAdmin(AuditedAdminMixin, admin.ModelAdmin):
    audit_category = AuditEntry.Category.USERS
    list_display = ("name", "kind", "can_send_alerts")
    list_filter = ("kind",)
    filter_horizontal = ("valleys",)
