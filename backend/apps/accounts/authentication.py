"""How a sign-in is recognised and how long it lasts."""

from datetime import timedelta

from django.conf import settings
from django.contrib.auth.backends import ModelBackend
from django.db import transaction
from django.utils import timezone
from rest_framework.authentication import TokenAuthentication
from rest_framework.exceptions import AuthenticationFailed

from apps.audit.models import AuditEntry
from apps.audit.services import record

from .models import SignInToken, User


def _oldest_valid():
    return timezone.now() - timedelta(days=settings.SIGN_IN_DAYS)


def start_sign_in(user):
    """A token for this device, valid for SIGN_IN_DAYS. Other devices keep their own; the ones
    that have ended are cleared away."""
    user.sign_ins.filter(created__lt=_oldest_valid()).delete()
    return user.sign_ins.create()


def end_all_sign_ins(user):
    user.sign_ins.all().delete()


def renew_sign_in(user):
    """A new token for this device; every other device is signed out."""
    end_all_sign_ins(user)
    return user.sign_ins.create()


class ExpiringTokenAuthentication(TokenAuthentication):
    model = SignInToken

    def authenticate_credentials(self, key):
        user, token = super().authenticate_credentials(key)
        if token.created < _oldest_valid():
            raise AuthenticationFailed("Your sign-in has ended. Please sign in again.")
        return user, token


class LockingBackend(ModelBackend):
    """Email and password for the Django admin, with the same lock as the dashboard (AC-04):
    five wrong tries lock the account for 15 minutes."""

    @transaction.atomic
    def authenticate(self, request, username=None, password=None, **kwargs):
        email = username or kwargs.get(User.USERNAME_FIELD) or ""
        # The row stays locked until the try is counted, so tries at the same moment count too
        user = User.objects.select_for_update(of=("self",)).filter(email__iexact=email.strip())
        user = user.first()
        if user is not None and user.is_locked:
            return None
        signed_in = super().authenticate(request, username=username, password=password, **kwargs)
        if signed_in is not None:
            signed_in.clear_failed_sign_ins()
        elif user is not None:
            user.register_failed_sign_in()
            if user.is_locked:
                record(user, AuditEntry.Category.USERS, "Locked after wrong passwords", user.email)
        return signed_in
