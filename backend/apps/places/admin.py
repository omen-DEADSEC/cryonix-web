from django.contrib import admin

from apps.audit.admin_log import AuditedAdminMixin

from .models import Valley, Village


class VillageInline(admin.TabularInline):
    model = Village
    extra = 0
    fields = ["name"]


@admin.register(Valley)
class ValleyAdmin(AuditedAdminMixin, admin.ModelAdmin):
    list_display = ["name", "district", "is_pilot"]
    list_filter = ["is_pilot", "district"]
    search_fields = ["name", "district"]
    inlines = [VillageInline]


@admin.register(Village)
class VillageAdmin(AuditedAdminMixin, admin.ModelAdmin):
    list_display = ["name", "valley"]
    list_filter = ["valley"]
    search_fields = ["name"]
