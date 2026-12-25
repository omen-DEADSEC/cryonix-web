from django.contrib import admin

from apps.audit.admin_log import AuditedAdminMixin
from apps.audit.models import AuditEntry

from .models import FetchRun, Lake, LakeNote, SatelliteImage


class LakeNoteInline(admin.TabularInline):
    model = LakeNote
    extra = 0


@admin.register(Lake)
class LakeAdmin(AuditedAdminMixin, admin.ModelAdmin):
    audit_category = AuditEntry.Category.LEVELS
    list_display = ["code", "name", "valley", "level", "hazard_rank"]
    list_filter = ["valley", "level"]
    search_fields = ["code", "name"]
    exclude = ["location"]
    inlines = [LakeNoteInline]


@admin.register(SatelliteImage)
class SatelliteImageAdmin(AuditedAdminMixin, admin.ModelAdmin):
    list_display = ["scene_id", "valley", "sensor", "acquired_at", "cloud_percent", "status"]
    list_filter = ["valley", "sensor", "status"]
    exclude = ["clouds"]


@admin.register(FetchRun)
class FetchRunAdmin(AuditedAdminMixin, admin.ModelAdmin):
    list_display = ["started_at", "status", "new_images", "downloaded", "failed"]
