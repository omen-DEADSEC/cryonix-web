"""Forms and lists of the Users and roles page (AC-06, AC-07, Figma W21)."""

from django.conf import settings
from rest_framework import serializers

from apps.organisations.models import Organisation

from .administration import account_status
from .models import STAFF_ROLES, AccountRequest, User
from .serializers import check_name

ROLE_CHOICES = [(role.value, role.label) for role in STAFF_ROLES]


class UserRowSerializer(serializers.ModelSerializer):
    role_label = serializers.CharField(source="get_role_display", read_only=True)
    organisation_name = serializers.CharField(source="organisation.name", default=None)
    valleys = serializers.SerializerMethodField()
    status = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id",
            "full_name",
            "email",
            "role",
            "role_label",
            "organisation",
            "organisation_name",
            "valleys",
            "status",
            "last_login",
        ]

    def get_valleys(self, user):
        if user.role != "staff":
            return "All"
        if user.organisation is None:
            return "None"
        names = [valley.name for valley in user.organisation.valleys.all()]
        return ", ".join(sorted(names)) or "None"

    def get_status(self, user):
        return account_status(user)


class UserChangeSerializer(serializers.Serializer):
    """AC-07: role, organisation and on/off. Only the fields sent are changed."""

    role = serializers.ChoiceField(choices=ROLE_CHOICES, required=False)
    organisation = serializers.PrimaryKeyRelatedField(
        queryset=Organisation.objects.all(), allow_null=True, required=False
    )
    is_active = serializers.BooleanField(required=False)


class InviteSerializer(serializers.Serializer):
    email = serializers.EmailField()
    full_name = serializers.CharField(max_length=150)
    role = serializers.ChoiceField(choices=ROLE_CHOICES)
    organisation = serializers.PrimaryKeyRelatedField(
        queryset=Organisation.objects.all(), allow_null=True, required=False, default=None
    )

    def validate_email(self, value):
        email = value.strip().lower()
        # Same rule as account requests (AC-02): official addresses only
        if email.rsplit("@", 1)[-1] in settings.ACCOUNT_REQUEST_BLOCKED_EMAIL_DOMAINS:
            raise serializers.ValidationError(
                "Use the person's official email, not a personal one."
            )
        if User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return email

    def validate_full_name(self, value):
        return check_name(value)


class ApproveSerializer(serializers.Serializer):
    role = serializers.ChoiceField(choices=ROLE_CHOICES)
    organisation = serializers.PrimaryKeyRelatedField(
        queryset=Organisation.objects.all(), allow_null=True, required=False, default=None
    )


class RejectSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=500)

    def validate_reason(self, value):
        value = " ".join(value.split())
        if len(value) < 5:
            raise serializers.ValidationError("Write the reason (at least 5 characters).")
        return value


class RequestRowSerializer(serializers.ModelSerializer):
    decided_by = serializers.CharField(source="decided_by.full_name", default=None)

    class Meta:
        model = AccountRequest
        fields = [
            "id",
            "full_name",
            "email",
            "organisation",
            "reason",
            "status",
            "created_at",
            "decided_by",
            "decided_at",
            "rejection_reason",
        ]


class AccountSetupSerializer(serializers.Serializer):
    token = serializers.CharField()
    new_password = serializers.CharField(trim_whitespace=False)
