from django.contrib import admin

from apps.audit.admin_log import AuditedAdminMixin
from apps.audit.models import AuditEntry

from .models import FetchRun, Lake, LakeFlag, LakeNote, SatelliteImage, WeatherCheck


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
    # The level changes only when an officer confirms a flag, or with the weather (LM-07, LM-08)
    readonly_fields = ["level", "hazard_score", "hazard_rank"]
    inlines = [LakeNoteInline]


class ReadOnlyAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(LakeFlag)
class LakeFlagAdmin(ReadOnlyAdmin):
    list_display = ["lake", "reason", "suggested_level", "status", "opened_at", "decided_by_name"]
    list_filter = ["status", "reason"]


@admin.register(WeatherCheck)
class WeatherCheckAdmin(ReadOnlyAdmin):
    list_display = ["lake", "day", "is_dangerous", "source", "error"]
    list_filter = ["is_dangerous"]


@admin.register(SatelliteImage)
class SatelliteImageAdmin(AuditedAdminMixin, admin.ModelAdmin):
    list_display = ["scene_id", "valley", "sensor", "acquired_at", "cloud_percent", "status"]
    list_filter = ["valley", "sensor", "status"]
    exclude = ["clouds"]


@admin.register(FetchRun)
class FetchRunAdmin(AuditedAdminMixin, admin.ModelAdmin):
    list_display = ["started_at", "status", "new_images", "downloaded", "failed"]
