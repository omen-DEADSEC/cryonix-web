"""Account rules that are not tied to one HTTP view."""

import math
import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.tokens import default_token_generator
from django.db import transaction
from django.utils import timezone
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from apps.audit.models import AuditEntry
from apps.audit.services import record
from apps.core.locks import lock_name
from apps.core.mail import deliver
from apps.notifications.services import account_request_waits

from . import sms
from .models import STAFF_ROLES, AccountRequest, PhoneVerification, Role, User

HOME_PATHS = {
    Role.ADMIN: "/admin-home",
    Role.OFFICER: "/officer-home",
    Role.STAFF: "/staff-home",
    Role.COMMUNITY: "/community-home",
}


def home_path_for(user: User) -> str:
    """The first screen a user sees after signing in (AC-04: home screen of the user's role)."""
    return HOME_PATHS[user.role]


# ---------- AC-02: staff account requests ----------


def notify_admins_of_request(account_request: AccountRequest) -> None:
    """Tell every active system administrator that a new request is waiting: in the dashboard
    (the bell) and by email."""
    account_request_waits(account_request)
    recipients = list(
        User.objects.filter(role=Role.ADMIN, is_active=True, email__isnull=False).values_list(
            "email", flat=True
        )
    )
    recipients += [email for _name, email in settings.ADMINS if email not in recipients]
    if not recipients:
        return
    deliver(
        subject=f"Cryonix: new staff account request from {account_request.full_name}",
        message=(
            "A new staff account request is waiting for review.\n\n"
            f"Name: {account_request.full_name}\n"
            f"Email: {account_request.email}\n"
            f"Organisation: {account_request.organisation}\n"
            f"Reason: {account_request.reason}\n\n"
            "Review it in Cryonix under Users and roles."
        ),
        recipients=recipients,
    )


# ---------- AC-03: community sign-up and sign-in with a phone code ----------


class CodeTooSoonError(Exception):
    """A code was sent a moment ago."""

    def __init__(self, seconds):
        super().__init__(f"Please wait {seconds} seconds before asking for a new code.")
        self.seconds = seconds


def _seconds_to_wait(phone: str) -> int:
    latest = PhoneVerification.objects.filter(phone=phone).first()
    if latest is None:
        return 0
    wait_until = latest.created_at + timedelta(seconds=settings.PHONE_CODE_RESEND_SECONDS)
    return max(0, math.ceil((wait_until - timezone.now()).total_seconds()))


@transaction.atomic
def _new_code(phone: str, consent_version: str) -> str:
    """Save a new code. Raises CodeTooSoonError within a minute of the last one, also when
    several requests for the same number arrive at once."""
    lock_name(f"phone-code:{phone}")
    wait = _seconds_to_wait(phone)
    if wait:
        raise CodeTooSoonError(wait)
    code = f"{secrets.randbelow(10**6):06d}"
    PhoneVerification.objects.create(
        phone=phone,
        code_hash=make_password(code),
        consent_version=consent_version,
        expires_at=timezone.now() + timedelta(minutes=settings.PHONE_CODE_VALID_MINUTES),
    )
    return code


def send_phone_code(phone: str, consent_version: str = "") -> None:
    """The same for every number, with or without an account: only the owner of the phone, who
    has the code, learns more about it."""
    code = _new_code(phone, consent_version)
    sms.send_sms(
        phone,
        f"Your Cryonix code is {code}. It ends in {settings.PHONE_CODE_VALID_MINUTES} minutes. "
        "Do not share it.",
    )


class PhoneResult:
    OK = "ok"
    WRONG_CODE = "wrong_code"
    HAS_ACCOUNT = "has_account"
    NO_ACCOUNT = "no_account"
    BLOCKED = "blocked"  # a switched-off member, or the number of a staff profile


def _right_code(phone: str, code: str) -> PhoneVerification | None:
    """The verification when the code is right. Every wrong try counts, also tries at the same
    moment: the row stays locked until the surrounding transaction ends."""
    verification = PhoneVerification.objects.select_for_update().filter(phone=phone).first()
    if verification is None or not verification.is_usable:
        return None
    if not check_password(code, verification.code_hash):
        verification.attempts += 1
        verification.save(update_fields=["attempts"])
        return None
    return verification


def _mark_used(verification: PhoneVerification) -> None:
    verification.used_at = timezone.now()
    verification.save(update_fields=["used_at"])


def _account_state(user: User | None) -> str:
    if user is None:
        return PhoneResult.NO_ACCOUNT
    if user.role != Role.COMMUNITY or not user.is_active:
        return PhoneResult.BLOCKED
    return PhoneResult.HAS_ACCOUNT


@transaction.atomic
def sign_up_community_member(phone, code, village, consent_version) -> tuple[str, User | None]:
    """The new account. When the number has one already the code stays valid, so the app can go
    on with the sign-in without a second SMS."""
    verification = _right_code(phone, code)
    if verification is None:
        return PhoneResult.WRONG_CODE, None
    state = _account_state(User.objects.filter(phone=phone).first())
    if state != PhoneResult.NO_ACCOUNT:
        return state, None
    _mark_used(verification)
    user = User.objects.create_user(
        phone=phone,
        role=Role.COMMUNITY,
        village=village,
        consent_version=consent_version,
        consented_at=timezone.now(),
    )
    return PhoneResult.OK, user


@transaction.atomic
def sign_in_community_member(phone: str, code: str) -> tuple[str, User | None]:
    """A member comes back: on a new phone, or after the sign-in has ended. Without an account
    the code stays valid for the sign-up."""
    verification = _right_code(phone, code)
    if verification is None:
        return PhoneResult.WRONG_CODE, None
    user = User.objects.filter(phone=phone).first()
    state = _account_state(user)
    if state != PhoneResult.HAS_ACCOUNT:
        return state, None
    _mark_used(verification)
    user.last_login = timezone.now()
    user.save(update_fields=["last_login"])
    return PhoneResult.OK, user


# ---------- AC-04: sign in ----------


class SignInResult:
    OK = "ok"
    WRONG = "wrong"
    LOCKED = "locked"


def _try_password(user: User, password: str) -> str:
    """Count a wrong try and lock the account after too many. The caller holds the row lock."""
    if user.is_locked:
        return SignInResult.LOCKED
    if user.check_password(password) and user.is_active:
        user.clear_failed_sign_ins()
        return SignInResult.OK
    user.register_failed_sign_in()
    if not user.is_locked:
        return SignInResult.WRONG
    record(user, AuditEntry.Category.USERS, "Locked after wrong passwords", user.email)
    return SignInResult.LOCKED


@transaction.atomic
def try_current_password(user: User, password: str) -> tuple[str, User]:
    """AC-11: the current password before a new one is set. Wrong tries count together with
    wrong sign-ins, so a computer that was left signed in cannot be used to guess it."""
    locked_row = User.objects.select_for_update(of=("self",)).get(pk=user.pk)
    return _try_password(locked_row, password), locked_row


def minutes_locked(user: User) -> str:
    """Such as "1 minute" or "14 minutes" until the account opens again."""
    minutes = max(1, math.ceil((user.locked_until - timezone.now()).total_seconds() / 60))
    return f"{minutes} minute{'s' if minutes != 1 else ''}"


@transaction.atomic
def sign_in(email: str, password: str) -> tuple[str, User | None]:
    """Check staff email and password, counting wrong tries per account.

    Unknown emails, community accounts and switched-off accounts get the same answer as a wrong
    password, so the response never tells whether an email is registered. The row of the account
    stays locked until the try is counted, so tries at the same moment count one by one.
    """
    users = User.objects.select_for_update(of=("self",))
    user = users.filter(email__iexact=email.strip(), role__in=STAFF_ROLES).first()
    if user is None:
        make_password(password)  # same work as a real check, so timing reveals nothing
        return SignInResult.WRONG, None
    result = _try_password(user, password)
    if result != SignInResult.OK:
        return result, user if result == SignInResult.LOCKED else None
    user.last_login = timezone.now()
    user.save(update_fields=["last_login"])
    record(user, AuditEntry.Category.USERS, "Signed in", user.email)  # AC-10
    return SignInResult.OK, user


# ---------- AC-05: password reset by email ----------


def send_password_reset(email: str) -> None:
    """Email a reset link if, and only if, the email belongs to an active staff account."""
    user = User.objects.filter(
        email__iexact=email.strip(), role__in=STAFF_ROLES, is_active=True
    ).first()
    if user is None or not user.has_usable_password():
        return
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    link = f"{settings.FRONTEND_URL.rstrip('/')}/reset-password/{uid}/{token}"
    minutes = settings.PASSWORD_RESET_TIMEOUT // 60
    deliver(
        subject="Cryonix: set a new password",
        message=(
            f"Hello {user.get_short_name() or ''},\n\n"
            "Someone asked to reset the password of your Cryonix account. To choose a new "
            f"password, open this link within {minutes} minutes:\n\n{link}\n\n"
            "The link works once. If you did not ask for this, ignore this email; your password "
            "stays the same."
        ),
        recipients=[user.email],
    )
