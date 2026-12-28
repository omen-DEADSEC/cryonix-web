from rest_framework import serializers

from apps.places.models import Village

from .models import TOKEN_LENGTH, PushDevice


class TokenSerializer(serializers.Serializer):
    token = serializers.RegexField(
        r"^[A-Za-z0-9_:.\-]{20,}$",
        max_length=TOKEN_LENGTH,
        error_messages={"invalid": "This is not a Firebase token."},
    )


class PushDeviceSerializer(TokenSerializer):
    village = serializers.PrimaryKeyRelatedField(
        queryset=Village.objects.filter(valley__is_pilot=True)
    )
    platform = serializers.ChoiceField(
        choices=PushDevice.Platform.choices, default=PushDevice.Platform.ANDROID
    )
