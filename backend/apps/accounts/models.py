"""Users, roles, staff account requests and phone verification codes.

Four roles (see the design milestone): system administrator, authority officer and
organisation staff use the web dashboard and sign in with email and password (AC-04);
community members use the mobile app and sign up with phone number and village (AC-03).
"""

import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator
from django.db import models
from django.utils import timezone

from .managers import UserManager

phone_validator = RegexValidator(
    regex=r"^\+923\d{9}$",
    message="Enter a Pakistani mobile number, for example 03001234567 or +923001234567.",
)


class Role(models.TextChoices):
    ADMIN = "admin", "System administrator"
    OFFICER = "officer", "Authority officer"
    STAFF = "staff", "Organisation staff"
    COMMUNITY = "community", "Community member"


# Roles that use the web dashboard and sign in with email and password
STAFF_ROLES = (Role.ADMIN, Role.OFFICER, Role.STAFF)


class Theme(models.TextChoices):
    """Screen theme chosen by the user (DR-06). Empty until the user picks one."""

    LIGHT = "light", "Light"
    DARK = "dark", "Dark"


class User(AbstractUser):
    username = None
    first_name = None
    last_name = None

    full_name = models.CharField(max_length=150, blank=True)
    email = models.EmailField("email address", unique=True, null=True, blank=True)
    phone = models.CharField(
        max_length=13, unique=True, null=True, blank=True, validators=[phone_validator]
    )
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.COMMUNITY)
    village = models.ForeignKey(
        "places.Village",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="residents",
    )
    # Staff belong to an organisation, which decides the valleys they see (AC-08)
    organisation = models.ForeignKey(
        "organisations.Organisation",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="members",
    )
    consent_version = models.CharField(max_length=20, blank=True)
    consented_at = models.DateTimeField(null=True, blank=True)

    # Sign-in protection (AC-04): wrong tries in a row and the end of the current lock
    failed_sign_in_count = models.PositiveSmallIntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)

    # Personal preferences: screen theme (DR-06) and notification emails (DR-04)
    theme = models.CharField(max_length=5, choices=Theme.choices, blank=True)
    email_notifications = models.BooleanField(default=True)
    # AC-11: which notification types the user wants at all (dashboard and email)
    lake_notifications = models.BooleanField(default=True)
    node_notifications = models.BooleanField(default=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    objects = UserManager()

    class Meta:
        ordering = ["full_name", "email"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(email__isnull=False) | models.Q(phone__isnull=False),
                name="user_has_email_or_phone",
            ),
        ]

    def __str__(self):
        return self.full_name or self.email or self.phone or f"User {self.pk}"

    def get_full_name(self):
        return self.full_name

    def get_short_name(self):
        return self.full_name.split(" ")[0] if self.full_name else ""

    @property
    def is_locked(self):
        return self.locked_until is not None and self.locked_until > timezone.now()

    def register_failed_sign_in(self):
        """Count a wrong password; lock the account after too many in a row."""
        self.failed_sign_in_count += 1
        if self.failed_sign_in_count >= settings.SIGN_IN_MAX_ATTEMPTS:
            self.locked_until = timezone.now() + timedelta(minutes=settings.SIGN_IN_LOCK_MINUTES)
            self.failed_sign_in_count = 0
        self.save(update_fields=["failed_sign_in_count", "locked_until"])

    def clear_failed_sign_ins(self):
        if self.failed_sign_in_count or self.locked_until:
            self.failed_sign_in_count = 0
            self.locked_until = None
            self.save(update_fields=["failed_sign_in_count", "locked_until"])


def new_token_key():
    return secrets.token_hex(20)


class SignInToken(models.Model):
    """One sign-in on one device (AC-04). Signing out ends this one only; a new password, a
    changed role or a switched-off account ends them all."""

    key = models.CharField(max_length=40, unique=True, default=new_token_key)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="sign_ins"
    )
    created = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"Sign-in of {self.user} at {self.created:%Y-%m-%d %H:%M}"


class AccountRequest(models.Model):
    """A visitor's request for a staff account (AC-02). Reviewed by an administrator (AC-06)."""

    class Status(models.TextChoices):
        WAITING = "waiting", "Waiting"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    full_name = models.CharField(max_length=150)
    email = models.EmailField()
    organisation = models.CharField(max_length=200)
    reason = models.TextField(max_length=1000)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.WAITING)
    created_at = models.DateTimeField(auto_now_add=True)

    # The administrator's decision (AC-06)
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="decided_requests",
    )
    decided_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.TextField(max_length=500, blank=True)
    account = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="account_request",
    )

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["email"],
                condition=models.Q(status="waiting"),
                name="one_waiting_request_per_email",
            ),
        ]

    def __str__(self):
        return f"{self.full_name} <{self.email}> ({self.get_status_display()})"


class PhoneVerification(models.Model):
    """A one-time code sent by SMS for a community sign-up or sign-in (AC-03). Only the hash is
    kept."""

    phone = models.CharField(max_length=13, validators=[phone_validator], db_index=True)
    code_hash = models.CharField(max_length=128)
    consent_version = models.CharField(max_length=20)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Code for {self.phone} at {self.created_at:%Y-%m-%d %H:%M}"

    @property
    def is_usable(self):
        return (
            self.used_at is None
            and self.expires_at > timezone.now()
            and self.attempts < settings.PHONE_CODE_MAX_ATTEMPTS
        )
