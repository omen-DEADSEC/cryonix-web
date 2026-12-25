from rest_framework import serializers

from apps.accounts.models import Role

from .models import AuditEntry
from .services import SYSTEM_ROLE


class AuditEntrySerializer(serializers.ModelSerializer):
    actor_role_label = serializers.SerializerMethodField()

    class Meta:
        model = AuditEntry
        fields = [
            "id",
            "created_at",
            "actor_name",
            "actor_role",
            "actor_role_label",
            "category",
            "action",
            "target",
            "is_sample",
        ]

    def get_actor_role_label(self, entry):
        if entry.actor_role == SYSTEM_ROLE:
            return "Automatic"
        return dict(Role.choices).get(entry.actor_role, entry.actor_role)
