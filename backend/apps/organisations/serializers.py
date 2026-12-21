from rest_framework import serializers

from apps.places.models import Valley

from .models import Organisation


class OrganisationSerializer(serializers.ModelSerializer):
    """Organisation form (AC-08): a name, a type and one or more valleys."""

    kind_label = serializers.CharField(source="get_kind_display", read_only=True)
    valleys = serializers.PrimaryKeyRelatedField(many=True, queryset=Valley.objects.all())
    valley_names = serializers.SlugRelatedField(
        source="valleys", many=True, read_only=True, slug_field="name"
    )
    user_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Organisation
        fields = [
            "id",
            "name",
            "kind",
            "kind_label",
            "valleys",
            "valley_names",
            "can_send_alerts",
            "user_count",
        ]

    def validate_name(self, value):
        name = " ".join(value.split())
        clash = Organisation.objects.filter(name__iexact=name)
        if self.instance:
            clash = clash.exclude(pk=self.instance.pk)
        if clash.exists():
            raise serializers.ValidationError("An organisation with this name already exists.")
        return name

    def validate_valleys(self, value):
        if not value:
            raise serializers.ValidationError("Choose at least one valley.")
        return value
