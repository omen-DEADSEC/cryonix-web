from rest_framework import serializers

from apps.organisations.services import can_see_valley
from apps.places.models import Valley


class ValleyQuerySerializer(serializers.Serializer):
    """`?valley=<id>` on the dashboard pages: a valley the signed-in user may see (AC-08)."""

    valley = serializers.PrimaryKeyRelatedField(queryset=Valley.objects.all())

    def validate_valley(self, valley):
        if not can_see_valley(self.context["request"].user, valley.name):
            raise serializers.ValidationError("Your organisation does not cover this valley.")
        return valley
