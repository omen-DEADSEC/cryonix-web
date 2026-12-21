from .models import SystemSettings

SETTINGS_ID = 1


def load_settings():
    """The single settings row, created with the defaults the first time."""
    settings, _ = SystemSettings.objects.get_or_create(pk=SETTINGS_ID)
    return settings
