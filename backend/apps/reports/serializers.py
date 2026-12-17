from datetime import timedelta

from rest_framework import serializers

from apps.places.models import Valley

MAX_RANGE = timedelta(days=366)


class ReportRequestSerializer(serializers.Serializer):
    """The choices on the report form: valley, date range and file type (DR-03)."""

    valley = serializers.PrimaryKeyRelatedField(queryset=Valley.objects.all())
    start = serializers.DateField()
    end = serializers.DateField()
    file_type = serializers.ChoiceField(choices=["pdf", "csv"])

    def validate(self, attrs):
        if attrs["start"] > attrs["end"]:
            raise serializers.ValidationError({"end": ["The end date must be on or after the start date."]})
        if attrs["end"] - attrs["start"] > MAX_RANGE:
            raise serializers.ValidationError({"end": ["Choose a range of one year or less."]})
        return attrs
