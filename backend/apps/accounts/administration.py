"""Account administration by system administrators (AC-06, AC-07).

Accounts are created without a password. The new user gets an email with a link to set one; the
link is signed, ends after ACCOUNT_SETUP_HOURS and works once (it stops matching as soon as a
password is set). Role, organisation and on/off changes sign the user out everywhere, so the
change applies at the next sign-in. Every action is written to the audit log (AC-10).
"""

import hashlib

from django.conf import settings
from django.core import signing
from django.db import transaction
from django.utils import timezone
from rest_framework.authtoken.models import Token

from apps.audit.models import AuditEntry
from apps.audit.services import record
from apps.core.mail import deliver

from .models import AccountRequest, Role, User

SETUP_SALT = "cryonix.accounts.setup"
USERS = AuditEntry.Category.USERS


class AdministrationError(Exception):
    """A rule stops the change; the message is shown to the administrator."""

    def __init__(self, message, field="detail"):
        super().__init__(message)
        self.field = field


def account_status(user):
    if not user.is_active:
        return "off"
    if not user.has_usable_password():
        return "invited"
    return "active"


# ---------- the account set-up link ----------


def _fingerprint(user):
    """Changes once the password is set, so an old link stops working."""
    return hashlib.sha256(f"{user.pk}:{user.password}".encode()).hexdigest()[:20]


def setup_token(user):
    return signing.dumps({"u": user.pk, "f": _fingerprint(user)}, salt=SETUP_SALT)


def user_for_setup_token(token):
    """The user the link belongs to, or None if it is wrong, used, ended or switched off."""
    try:
        data = signing.loads(token, salt=SETUP_SALT, max_age=settings.ACCOUNT_SETUP_HOURS * 60 * 60)
    except signing.BadSignature:
        return None
    user = User.objects.filter(pk=data.get("u"), is_active=True).first()
    if user is None or user.has_usable_password() or data.get("f") != _fingerprint(user):
        return None
    return user


def _send_setup_email(user):
    link = f"{settings.FRONTEND_URL.rstrip('/')}/set-up-account/{setup_token(user)}"
    return deliver(
        subject="Cryonix: your account is ready",
        message=(
            f"Hello {user.get_short_name() or ''},\n\n"
            f"A Cryonix account was made for you with the role {user.get_role_display()}.\n"
            f"Open this link within {settings.ACCOUNT_SETUP_HOURS} hours to choose your "
            f"password:\n\n{link}\n\nThe link works once. Then sign in with {user.email}."
        ),
        recipients=[user.email],
    )


def complete_setup(user, password):
    user.set_password(password)
    user.save(update_fields=["password"])
    record(user, USERS, "Set up account", user.email)


# ---------- creating accounts ----------


def _check_organisation(role, organisation):
    if role == Role.STAFF and organisation is None:
        raise AdministrationError(
            "Choose the organisation of this staff member; it decides the valleys they see.",
            "organisation",
        )


def _create_account(email, full_name, role, organisation):
    if User.objects.filter(email__iexact=email).exists():
        raise AdministrationError("An account with this email already exists.", "email")
    _check_organisation(role, organisation)
    user = User.objects.create_user(
        email=email, full_name=full_name, role=role, organisation=organisation
    )
    transaction.on_commit(lambda: _send_setup_email(user))
    return user


@transaction.atomic
def invite(by, email, full_name, role, organisation):
    user = _create_account(email, full_name, role, organisation)
    record(by, USERS, "Invited user", f"{user.full_name or user.email} · {user.get_role_display()}")
    return user


@transaction.atomic
def _new_setup_link(by, user):
    user.set_unusable_password()  # the earlier link stops working
    user.save(update_fields=["password"])
    record(by, USERS, "Sent invitation again", user.full_name or user.email, {"user": user.pk})


def invite_again(by, user):
    """A new set-up email for someone who did not use the first link in time."""
    if account_status(user) != "invited":
        raise AdministrationError("This person has already set up the account, or it is off.")
    _new_setup_link(by, user)
    if not _send_setup_email(user):
        raise AdministrationError("The email could not be sent. Please try again later.")


def _decide(account_request, by, status):
    if account_request.status != AccountRequest.Status.WAITING:
        raise AdministrationError("This request was already decided.")
    account_request.status = status
    account_request.decided_by = by
    account_request.decided_at = timezone.now()


@transaction.atomic
def approve(account_request, by, role, organisation):
    """AC-06: the person gets one role and an email to set their password."""
    _decide(account_request, by, AccountRequest.Status.APPROVED)
    user = _create_account(account_request.email, account_request.full_name, role, organisation)
    account_request.account = user
    account_request.save()
    record(
        by,
        USERS,
        "Approved account request",
        f"{user.full_name} · {user.get_role_display()}",
        {"request": account_request.pk, "user": user.pk},
    )
    return user


@transaction.atomic
def reject(account_request, by, reason):
    """AC-06: the request keeps the reason."""
    _decide(account_request, by, AccountRequest.Status.REJECTED)
    account_request.rejection_reason = reason
    account_request.save()
    record(
        by,
        USERS,
        "Rejected account request",
        f"{account_request.full_name} · {reason}",
        {"request": account_request.pk, "reason": reason},
    )


# ---------- changing accounts (AC-07) ----------


def _is_last_active_admin(user):
    return (
        user.role == Role.ADMIN
        and user.is_active
        and not User.objects.filter(role=Role.ADMIN, is_active=True).exclude(pk=user.pk).exists()
    )


def _check_change(by, user, role, is_active):
    loses_admin = (role is not None and role != Role.ADMIN) or is_active is False
    if user.pk == by.pk and (role not in (None, user.role) or is_active is False):
        raise AdministrationError("You cannot change your own role or switch your own account off.")
    if loses_admin and _is_last_active_admin(user):
        raise AdministrationError("Keep at least one active system administrator.")


@transaction.atomic
def change(by, user, role=None, organisation=..., is_active=None):
    """Change role, organisation or on/off. `organisation=...` means "not given"."""
    _check_change(by, user, role, is_active)
    new_role = role or user.role
    new_organisation = user.organisation if organisation is ... else organisation
    _check_organisation(new_role, new_organisation)

    name = user.full_name or user.email
    changed = []
    if new_role != user.role:
        record(
            by,
            USERS,
            "Changed role",
            f"{name}: {user.get_role_display()} → {Role(new_role).label}",
            {"user": user.pk, "old": user.role, "new": new_role},
        )
        user.role = new_role
        changed.append("role")
    if new_organisation != user.organisation:
        record(
            by,
            USERS,
            "Changed organisation",
            f"{name}: {user.organisation or 'none'} → {new_organisation or 'none'}",
            {"user": user.pk},
        )
        user.organisation = new_organisation
        changed.append("organisation")
    if is_active is not None and is_active != user.is_active:
        action = "Switched account on" if is_active else "Switched account off"
        record(by, USERS, action, name, {"user": user.pk})
        user.is_active = is_active
        changed.append("is_active")

    if changed:
        user.save(update_fields=changed)
        # Signed out everywhere: the change applies at the next sign-in (AC-07)
        Token.objects.filter(user=user).delete()
    return changed
