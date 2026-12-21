"""Account rules that are not tied to one HTTP view."""

import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from apps.audit.models import AuditEntry
from apps.audit.services import record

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
    """Tell every active system administrator that a new request is waiting."""
    recipients = list(
        User.objects.filter(role=Role.ADMIN, is_active=True, email__isnull=False).values_list(
            "email", flat=True
        )
    )
    recipients += [email for _name, email in settings.ADMINS if email not in recipients]
    if not recipients:
        return
    send_mail(
        subject=f"Cryonix: new staff account request from {account_request.full_name}",
        message=(
            "A new staff account request is waiting for review.\n\n"
            f"Name: {account_request.full_name}\n"
            f"Email: {account_request.email}\n"
            f"Organisation: {account_request.organisation}\n"
            f"Reason: {account_request.reason}\n\n"
            "Review it in Cryonix under Users and roles."
        ),
        from_email=None,
        recipient_list=recipients,
    )


# ---------- AC-03: community sign-up with phone code ----------


def _new_code() -> str:
    return f"{secrets.randbelow(10**6):06d}"


def seconds_until_new_code_allowed(phone: str) -> int:
    latest = PhoneVerification.objects.filter(phone=phone).first()
    if latest is None:
        return 0
    wait_until = latest.created_at + timedelta(seconds=settings.PHONE_CODE_RESEND_SECONDS)
    return max(0, int((wait_until - timezone.now()).total_seconds()))


def send_phone_code(phone: str, consent_version: str) -> PhoneVerification:
    code = _new_code()
    verification = PhoneVerification.objects.create(
        phone=phone,
        code_hash=make_password(code),
        consent_version=consent_version,
        expires_at=timezone.now() + timedelta(minutes=settings.PHONE_CODE_VALID_MINUTES),
    )
    sms.send_sms(
        phone,
        f"Your Cryonix code is {code}. It ends in {settings.PHONE_CODE_VALID_MINUTES} minutes. "
        "Do not share it.",
    )
    return verification


def check_phone_code(phone: str, code: str) -> PhoneVerification | None:
    """Return the matching usable verification, or None. Every wrong try counts."""
    verification = PhoneVerification.objects.filter(phone=phone).first()
    if verification is None or not verification.is_usable:
        return None
    if not check_password(code, verification.code_hash):
        verification.attempts += 1
        verification.save(update_fields=["attempts"])
        return None
    return verification


@transaction.atomic
def create_community_member(verification: PhoneVerification, village, consent_version) -> User:
    verification.used_at = timezone.now()
    verification.save(update_fields=["used_at"])
    return User.objects.create_user(
        phone=verification.phone,
        role=Role.COMMUNITY,
        village=village,
        consent_version=consent_version,
        consented_at=timezone.now(),
    )


# ---------- AC-04: sign in ----------


class SignInResult:
    OK = "ok"
    WRONG = "wrong"
    LOCKED = "locked"


def sign_in(email: str, password: str) -> tuple[str, User | None]:
    """Check staff email and password, counting wrong tries per account.

    Unknown emails, community accounts and switched-off accounts get the same answer as a wrong
    password, so the response never tells whether an email is registered.
    """
    user = User.objects.filter(email__iexact=email.strip(), role__in=STAFF_ROLES).first()
    if user is None:
        make_password(password)  # same work as a real check, so timing reveals nothing
        return SignInResult.WRONG, None
    if user.is_locked:
        return SignInResult.LOCKED, user
    if not user.check_password(password) or not user.is_active:
        user.register_failed_sign_in()
        if user.is_locked:
            record(user, AuditEntry.Category.USERS, "Locked after wrong passwords", user.email)
            return SignInResult.LOCKED, user
        return SignInResult.WRONG, None
    user.clear_failed_sign_ins()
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
    send_mail(
        subject="Cryonix: set a new password",
        message=(
            f"Hello {user.get_short_name() or ''},\n\n"
            "Someone asked to reset the password of your Cryonix account. To choose a new "
            f"password, open this link within {minutes} minutes:\n\n{link}\n\n"
            "The link works once. If you did not ask for this, ignore this email; your password "
            "stays the same."
        ),
        from_email=None,
        recipient_list=[user.email],
    )
