"""Settings form (DR-05): every value is checked before it is saved."""

from rest_framework import serializers

from apps.places.models import Valley

from .models import SystemSettings

MIN_MESSAGE_LENGTH = 10
TEMPLATE_FIELDS = ("watch_message", "warning_message", "all_clear_message")
NUMBER_FIELDS = (
    "advisory_growth_percent",
    "watch_growth_percent",
    "heat_above_normal_c",
    "heat_days",
    "heavy_rain_mm",
    "shelter_filling_percent",
    "node_report_minutes",
    "node_silent_after_missed",
    "satellite_check_hours",
)
NUMBER_MESSAGES = {"null": "Enter a number.", "invalid": "Enter a whole number."}
CHANNEL_FIELDS = ("lora_enabled", "app_enabled", "cell_broadcast_enabled")


class SystemSettingsSerializer(serializers.ModelSerializer):
    # Valleys Cryonix monitors now (pilot valleys), by id
    active_valleys = serializers.PrimaryKeyRelatedField(
        many=True, queryset=Valley.objects.all(), required=False
    )

    class Meta:
        model = SystemSettings
        fields = [
            "advisory_growth_percent",
            "watch_growth_percent",
            "watch_needs_weather_risk",
            "heat_above_normal_c",
            "heat_days",
            "heavy_rain_mm",
            "shelter_filling_percent",
            "node_report_minutes",
            "node_silent_after_missed",
            "satellite_check_hours",
            *TEMPLATE_FIELDS,
            *CHANNEL_FIELDS,
            "active_valleys",
            "updated_at",
        ]
        read_only_fields = ["updated_at"]
        extra_kwargs = {field: {"error_messages": NUMBER_MESSAGES} for field in NUMBER_FIELDS}

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["active_valleys"] = list(
            Valley.objects.filter(is_pilot=True).order_by("id").values_list("id", flat=True)
        )
        return data

    def validate(self, attrs):
        current = {field: getattr(self.instance, field) for field in self.Meta.fields[:-2]}
        merged = {**current, **attrs}
        errors = {}

        if merged["watch_growth_percent"] <= merged["advisory_growth_percent"]:
            errors["watch_growth_percent"] = [
                f"Watch must be higher than Advisory (now {merged['advisory_growth_percent']}%)."
            ]
        for field in TEMPLATE_FIELDS:
            text = merged[field].strip()
            attrs[field] = text if field in attrs else merged[field]
            if len(text) < MIN_MESSAGE_LENGTH:
                errors[field] = [f"Write at least {MIN_MESSAGE_LENGTH} characters."]
        if not any(merged[field] for field in CHANNEL_FIELDS):
            errors["channels"] = ["Keep at least one alert channel on."]
        if "active_valleys" in attrs and not attrs["active_valleys"]:
            errors["active_valleys"] = ["Keep at least one valley active."]

        if errors:
            raise serializers.ValidationError(errors)
        return attrs
