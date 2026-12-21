from django.contrib import admin

from .models import Organisation


@admin.register(Organisation)
class OrganisationAdmin(admin.ModelAdmin):
    list_display = ("name", "kind", "can_send_alerts")
    list_filter = ("kind",)
    filter_horizontal = ("valleys",)
