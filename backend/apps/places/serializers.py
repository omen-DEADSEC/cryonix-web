from rest_framework import serializers

from .models import Valley, Village


class VillageSerializer(serializers.ModelSerializer):
    valley = serializers.CharField(source="valley.name")

    class Meta:
        model = Village
        fields = ["id", "name", "valley"]


class PilotValleySerializer(serializers.ModelSerializer):
    villages = serializers.SlugRelatedField(many=True, read_only=True, slug_field="name")

    class Meta:
        model = Valley
        fields = ["name", "district", "description", "villages"]


class ValleySerializer(serializers.ModelSerializer):
    """Valleys for the dashboard: the valley picker, reports (DR-03) and settings (DR-05)."""

    village_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Valley
        fields = ["id", "name", "district", "is_pilot", "village_count"]
