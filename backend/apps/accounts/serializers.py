import re

from django.conf import settings
from django.contrib.auth import password_validation
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode
from rest_framework import serializers

from apps.notifications.services import kinds_for_role
from apps.places.models import Village

from .consent import CONSENT_VERSION
from .models import STAFF_ROLES, AccountRequest, Role, User, phone_validator
from .roles import allowed_actions
from .services import community_member, home_path_for


def normalise_phone(value: str) -> str:
    """Accept 03001234567, 0300-1234567, 923001234567 or +923001234567; store +923001234567."""
    digits = re.sub(r"[\s\-()]", "", value or "")
    if digits.startswith("0") and len(digits) == 11:
        digits = "+92" + digits[1:]
    elif digits.startswith("92") and len(digits) == 12:
        digits = "+" + digits
    phone_validator(digits)
    return digits


def check_name(value: str) -> str:
    """A name of a person: tidy spaces, and at least two letters of any alphabet."""
    name = " ".join(value.split())
    if sum(character.isalpha() for character in name) < 2:
        raise serializers.ValidationError("Write your name (at least 2 letters).")
    return name


# ---------- AC-02 ----------


class AccountRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = AccountRequest
        fields = ["full_name", "email", "organisation", "reason"]
        extra_kwargs = {
            "full_name": {"trim_whitespace": True},
            "organisation": {"trim_whitespace": True},
            "reason": {"trim_whitespace": True},
        }
        # The duplicate rule is checked in validate_email with a clearer message
        validators = []

    def validate_email(self, value):
        email = value.strip().lower()
        domain = email.rsplit("@", 1)[-1]
        if domain in settings.ACCOUNT_REQUEST_BLOCKED_EMAIL_DOMAINS:
            raise serializers.ValidationError(
                "Use the official email address of your organisation, not a personal one."
            )
        if User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError(
                "An account with this email already exists. Sign in or reset your password."
            )
        if AccountRequest.objects.filter(
            email__iexact=email, status=AccountRequest.Status.WAITING
        ).exists():
            raise serializers.ValidationError(
                "A request for this email is already waiting for review."
            )
        return email

    def validate_full_name(self, value):
        return check_name(value)

    def validate_reason(self, value):
        if len(value) < 10:
            raise serializers.ValidationError("Please explain in a few words why you need access.")
        return value


# ---------- AC-03 ----------


class ConsentMixin(serializers.Serializer):
    consent_accepted = serializers.BooleanField()
    consent_version = serializers.CharField()

    def validate_consent_accepted(self, value):
        if value is not True:
            raise serializers.ValidationError("You must accept the consent text to continue.")
        return value

    def validate_consent_version(self, value):
        if value != CONSENT_VERSION:
            raise serializers.ValidationError(
                "The consent text has changed. Read the new text and accept it again."
            )
        return value


class SendPhoneCodeSerializer(ConsentMixin):
    phone = serializers.CharField()

    def validate_phone(self, value):
        phone = normalise_phone(value)
        if User.objects.filter(phone=phone).exists():
            raise serializers.ValidationError(
                "This phone number is already registered. Sign in with it instead."
            )
        return phone


class CommunitySignUpSerializer(ConsentMixin):
    phone = serializers.CharField()
    code = serializers.RegexField(r"^\d{6}$", error_messages={"invalid": "Enter the 6-digit code."})
    village = serializers.PrimaryKeyRelatedField(
        queryset=Village.objects.filter(valley__is_pilot=True)
    )

    def validate_phone(self, value):
        phone = normalise_phone(value)
        if User.objects.filter(phone=phone).exists():
            raise serializers.ValidationError(
                "This phone number is already registered. Sign in with it instead."
            )
        return phone


class CommunityPhoneSerializer(serializers.Serializer):
    """The number of a member who comes back."""

    phone = serializers.CharField()

    def validate_phone(self, value):
        phone = normalise_phone(value)
        if community_member(phone) is None:
            raise serializers.ValidationError("This number has no account yet. Sign up first.")
        return phone


class CommunitySignInSerializer(CommunityPhoneSerializer):
    code = serializers.RegexField(r"^\d{6}$", error_messages={"invalid": "Enter the 6-digit code."})


# ---------- AC-04 ----------


class SignInSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(trim_whitespace=False)


class UserSerializer(serializers.ModelSerializer):
    role_label = serializers.CharField(source="get_role_display", read_only=True)
    home_path = serializers.SerializerMethodField()
    village = serializers.StringRelatedField()
    village_id = serializers.IntegerField(read_only=True, allow_null=True)
    organisation = serializers.StringRelatedField()
    # What this role may do (AC-09); the web app builds its menus from it
    permissions = serializers.SerializerMethodField()
    # Notification types this role receives; the profile shows a switch for each (AC-11)
    notification_kinds = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id",
            "full_name",
            "email",
            "phone",
            "role",
            "role_label",
            "home_path",
            "village",
            "village_id",
            "theme",
            "email_notifications",
            "lake_notifications",
            "node_notifications",
            "notification_kinds",
            "organisation",
            "permissions",
        ]
        read_only_fields = fields

    def get_home_path(self, user):
        return home_path_for(user)

    def get_permissions(self, user):
        return allowed_actions(user.role)

    def get_notification_kinds(self, user):
        return kinds_for_role(user.role)


class ProfileSerializer(serializers.ModelSerializer):
    """What a signed-in user may change about themselves: name and phone (AC-11), theme
    (DR-06), notification emails (DR-04) and each notification type (AC-11). Community members
    also change their village (CA-01)."""

    full_name = serializers.CharField(max_length=150, required=False)
    phone = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    village = serializers.PrimaryKeyRelatedField(
        queryset=Village.objects.filter(valley__is_pilot=True), required=False
    )

    class Meta:
        model = User
        fields = [
            "full_name",
            "phone",
            "village",
            "theme",
            "email_notifications",
            "lake_notifications",
            "node_notifications",
        ]

    def validate_full_name(self, value):
        return check_name(value)

    def validate_village(self, value):
        if self.instance.role != Role.COMMUNITY:
            raise serializers.ValidationError("Only community members have a village.")
        return value

    def validate_phone(self, value):
        if not value or not value.strip():
            return None  # the phone number is optional for staff
        try:
            phone = normalise_phone(value)
        except DjangoValidationError as error:
            raise serializers.ValidationError(error.messages) from error
        if User.objects.filter(phone=phone).exclude(pk=self.instance.pk).exists():
            raise serializers.ValidationError("Another account already uses this number.")
        return phone


class ChangePasswordSerializer(serializers.Serializer):
    """AC-11: change the password while signed in; the current one is asked first."""

    current_password = serializers.CharField(trim_whitespace=False)
    new_password = serializers.CharField(trim_whitespace=False)

    def validate_current_password(self, value):
        if not self.context["user"].check_password(value):
            raise serializers.ValidationError("Your current password is not right.")
        return value

    def validate(self, attrs):
        if attrs["new_password"] == attrs["current_password"]:
            raise serializers.ValidationError(
                {"new_password": "Choose a password that is different from the current one."}
            )
        try:
            password_validation.validate_password(attrs["new_password"], self.context["user"])
        except DjangoValidationError as error:
            raise serializers.ValidationError({"new_password": list(error.messages)}) from error
        return attrs


# ---------- AC-05 ----------


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class PasswordResetConfirmSerializer(serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()
    new_password = serializers.CharField(trim_whitespace=False)

    invalid_link_message = "This reset link is not valid any more. Ask for a new one."

    def validate(self, attrs):
        try:
            pk = force_str(urlsafe_base64_decode(attrs["uid"]))
            user = User.objects.get(pk=pk, role__in=STAFF_ROLES, is_active=True)
        except (ValueError, TypeError, OverflowError, User.DoesNotExist):
            raise serializers.ValidationError({"token": self.invalid_link_message}) from None
        if not default_token_generator.check_token(user, attrs["token"]):
            raise serializers.ValidationError({"token": self.invalid_link_message})
        try:
            password_validation.validate_password(attrs["new_password"], user)
        except DjangoValidationError as error:
            raise serializers.ValidationError({"new_password": list(error.messages)}) from None
        attrs["user"] = user
        return attrs
