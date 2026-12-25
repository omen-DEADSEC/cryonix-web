"""How a sign-in is recognised and how long it lasts."""

from datetime import timedelta

from django.conf import settings
from django.contrib.auth.backends import ModelBackend
from django.utils import timezone
from rest_framework.authentication import TokenAuthentication
from rest_framework.authtoken.models import Token
from rest_framework.exceptions import AuthenticationFailed

from apps.audit.models import AuditEntry
from apps.audit.services import record

from .models import User


def start_sign_in(user):
    """The user's token, valid for SIGN_IN_DAYS from now. Several devices share it."""
    token, _created = Token.objects.get_or_create(user=user)
    if _has_ended(token):  # an ended token is never used again
        return renew_sign_in(user)
    Token.objects.filter(pk=token.pk).update(created=timezone.now())
    return token


def renew_sign_in(user):
    """A new token: every device that still uses the old one is signed out."""
    Token.objects.filter(user=user).delete()
    return Token.objects.create(user=user)


def _has_ended(token):
    return token.created < timezone.now() - timedelta(days=settings.SIGN_IN_DAYS)


class ExpiringTokenAuthentication(TokenAuthentication):
    def authenticate_credentials(self, key):
        user, token = super().authenticate_credentials(key)
        if _has_ended(token):
            raise AuthenticationFailed("Your sign-in has ended. Please sign in again.")
        return user, token


class LockingBackend(ModelBackend):
    """Email and password for the Django admin, with the same lock as the dashboard (AC-04):
    five wrong tries lock the account for 15 minutes."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        email = username or kwargs.get(User.USERNAME_FIELD) or ""
        user = User.objects.filter(email__iexact=email.strip()).first()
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
