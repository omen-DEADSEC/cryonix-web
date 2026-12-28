from django.contrib import admin

from .models import PushDevice


@admin.register(PushDevice)
class PushDeviceAdmin(admin.ModelAdmin):
    """How many phones each village has. The token is left out: it lets one send to a phone."""

    list_display = ["village", "platform", "created_at", "updated_at"]
    list_filter = ["village", "platform"]
    fields = ["village", "platform", "created_at", "updated_at"]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
