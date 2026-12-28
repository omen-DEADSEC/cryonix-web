from rest_framework import serializers

from .models import Valley, Village


class VillageSerializer(serializers.ModelSerializer):
    """`lat` and `lng` let the phone find the nearest village itself (CA-01), so its own
    position is never sent. They are None when the position is not known."""

    valley = serializers.CharField(source="valley.name")
    district = serializers.CharField(source="valley.district")
    lat = serializers.SerializerMethodField()
    lng = serializers.SerializerMethodField()

    class Meta:
        model = Village
        fields = ["id", "name", "valley", "district", "lat", "lng"]

    def get_lat(self, village):
        return village.location.y if village.location else None

    def get_lng(self, village):
        return village.location.x if village.location else None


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
