"""System settings an administrator can change (DR-05, Figma W24). One row only."""

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

SMS_LENGTH = 160  # a message must fit one SMS, because the app cannot read SMS (it stands alone)


class SystemSettings(models.Model):
    # Alert thresholds: how far a lake's area is above its past maximum
    advisory_growth_percent = models.PositiveSmallIntegerField(
        default=5, validators=[MinValueValidator(1), MaxValueValidator(100)]
    )
    watch_growth_percent = models.PositiveSmallIntegerField(
        default=10, validators=[MinValueValidator(1), MaxValueValidator(100)]
    )
    watch_needs_weather_risk = models.BooleanField(
        default=True,
        help_text="Watch only when growth and a heat wave or heavy rain occur together",
    )
    # Dangerous weather (LM-08): a heat wave or heavy rain in the forecast
    heat_above_normal_c = models.PositiveSmallIntegerField(
        default=5, validators=[MinValueValidator(1), MaxValueValidator(20)]
    )
    heat_days = models.PositiveSmallIntegerField(
        default=3, validators=[MinValueValidator(1), MaxValueValidator(7)]
    )
    # Empty = rain does not count yet: the limit is still to be decided with the supervisor
    heavy_rain_mm = models.PositiveSmallIntegerField(
        null=True, blank=True, validators=[MinValueValidator(1), MaxValueValidator(500)]
    )
    shelter_filling_percent = models.PositiveSmallIntegerField(
        default=90, validators=[MinValueValidator(50), MaxValueValidator(100)]
    )

    # Monitoring intervals
    node_report_minutes = models.PositiveSmallIntegerField(
        default=15, validators=[MinValueValidator(5), MaxValueValidator(1440)]
    )
    node_silent_after_missed = models.PositiveSmallIntegerField(
        default=3, validators=[MinValueValidator(1), MaxValueValidator(10)]
    )
    satellite_check_hours = models.PositiveSmallIntegerField(
        default=24, validators=[MinValueValidator(1), MaxValueValidator(168)]
    )

    # Message templates for each alert level
    watch_message = models.CharField(
        max_length=SMS_LENGTH,
        default="Be ready to move. The lake above your village is higher than normal.",
    )
    warning_message = models.CharField(
        max_length=SMS_LENGTH,
        default="Move to your safe point now. Follow the marked path. Do not cross the river.",
    )
    all_clear_message = models.CharField(
        max_length=SMS_LENGTH,
        default="The danger has passed. Wait for local guidance before returning.",
    )

    # Alert channels
    lora_enabled = models.BooleanField("LoRa mesh to loudspeakers", default=True)
    app_enabled = models.BooleanField("Mobile app push notifications", default=True)
    cell_broadcast_enabled = models.BooleanField("Cell broadcast and robocall", default=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "system settings"
        verbose_name_plural = "system settings"

    def __str__(self):
        return "System settings"
