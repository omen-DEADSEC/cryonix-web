"""Account API.

/api/accounts/requests/               POST  AC-02 request a staff account (public)
/api/accounts/community/consent/      GET   AC-03 consent text shown before the number is saved
/api/accounts/community/send-code/    POST  AC-03 send a one-time code by SMS
/api/accounts/community/sign-up/      POST  AC-03 confirm the code and create the account
/api/accounts/community/sign-in/code/ POST  AC-03 send a code to sign in again
/api/accounts/community/sign-in/      POST  AC-03 confirm the code and sign in again
/api/auth/sign-in/                    POST  AC-04 staff sign in with email and password
/api/auth/sign-out/                   POST  AC-04 end the sign-in of this device
/api/auth/me/                         GET   AC-04 the signed-in user and their home screen
                                      PATCH AC-11 name, phone and notification choices
/api/auth/change-password/            POST  AC-11 change the password while signed in
/api/auth/password-reset/             POST  AC-05 email a reset link
/api/auth/password-reset/confirm/     POST  AC-05 set the new password with the link
"""

from django.conf import settings
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.models import AuditEntry
from apps.audit.services import record

from . import services
from .authentication import end_all_sign_ins, renew_sign_in, start_sign_in
from .consent import CONSENT_TEXT, CONSENT_VERSION
from .models import SignInToken
from .serializers import (
    AccountRequestSerializer,
    ChangePasswordSerializer,
    CommunityPhoneSerializer,
    CommunitySignInSerializer,
    CommunitySignUpSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    ProfileSerializer,
    SendPhoneCodeSerializer,
    SignInSerializer,
    UserSerializer,
)


class PublicAPIView(APIView):
    """Open to visitors. No authentication, so a stale token never blocks a public form."""

    permission_classes = [AllowAny]
    authentication_classes = []


def _signed_in_response(user, status_code=status.HTTP_200_OK):
    token = start_sign_in(user)
    return Response({"token": token.key, "user": UserSerializer(user).data}, status=status_code)


# ---------- AC-02 ----------


class AccountRequestView(PublicAPIView):
    throttle_scope = "account_request"

    def post(self, request):
        serializer = AccountRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        account_request = serializer.save()
        services.notify_admins_of_request(account_request)
        return Response(
            {
                "detail": "Your request was received. An administrator will review it and "
                "you will get an email when your account is ready."
            },
            status=status.HTTP_201_CREATED,
        )


# ---------- AC-03 ----------


class ConsentView(PublicAPIView):
    def get(self, request):
        return Response({"version": CONSENT_VERSION, "text": CONSENT_TEXT})


def _send_code(phone, consent_version=""):
    try:
        services.send_phone_code(phone, consent_version)
    except services.CodeTooSoonError as error:
        return Response(
            {"detail": str(error)},
            status=status.HTTP_429_TOO_MANY_REQUESTS,
            headers={"Retry-After": str(error.seconds)},
        )
    return Response(
        {
            "detail": "A 6-digit code was sent by SMS.",
            "valid_minutes": settings.PHONE_CODE_VALID_MINUTES,
        },
        status=status.HTTP_202_ACCEPTED,
    )


# Answers after the code step, by field
PHONE_ERRORS = {
    services.PhoneResult.WRONG_CODE: {
        "code": ["The code is wrong or has ended. Ask for a new code."]
    },
    services.PhoneResult.HAS_ACCOUNT: {
        "phone": ["This phone number is already registered. Sign in with it instead."]
    },
    services.PhoneResult.NO_ACCOUNT: {"phone": ["This number has no account yet. Sign up first."]},
    services.PhoneResult.BLOCKED: {
        "phone": ["This number cannot be used. Ask your administrator."]
    },
}


def _phone_answer(result, user, success):
    if result == services.PhoneResult.OK:
        return _signed_in_response(user, success)
    return Response({**PHONE_ERRORS[result], "reason": result}, status.HTTP_400_BAD_REQUEST)


class SendPhoneCodeView(PublicAPIView):
    throttle_scope = "phone_code"

    def post(self, request):
        serializer = SendPhoneCodeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        return _send_code(data["phone"], data["consent_version"])


class CommunitySignUpView(PublicAPIView):
    throttle_scope = "phone_sign_in"

    def post(self, request):
        serializer = CommunitySignUpSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        result, user = services.sign_up_community_member(
            data["phone"], data["code"], data["village"], data["consent_version"]
        )
        return _phone_answer(result, user, status.HTTP_201_CREATED)


class SignInCodeView(PublicAPIView):
    """A code to sign in again: a new phone, or a sign-in that ended."""

    throttle_scope = "phone_code"

    def post(self, request):
        serializer = CommunityPhoneSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return _send_code(serializer.validated_data["phone"])


class CommunitySignInView(PublicAPIView):
    throttle_scope = "phone_sign_in"

    def post(self, request):
        serializer = CommunitySignInSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        result, user = services.sign_in_community_member(data["phone"], data["code"])
        return _phone_answer(result, user, status.HTTP_200_OK)


# ---------- AC-04 ----------


class SignInView(PublicAPIView):
    throttle_scope = "sign_in"

    def post(self, request):
        serializer = SignInSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result, user = services.sign_in(
            serializer.validated_data["email"], serializer.validated_data["password"]
        )
        if result == services.SignInResult.LOCKED:
            return Response(
                {
                    "detail": "Too many wrong tries. Your account is locked. Try again in "
                    f"{services.minutes_locked(user)}.",
                    "code": "locked",
                },
                status=status.HTTP_403_FORBIDDEN,
            )
        if result == services.SignInResult.WRONG:
            return Response(
                {"detail": "Email or password is not correct.", "code": "wrong_credentials"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return _signed_in_response(user)


class SignOutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if isinstance(request.auth, SignInToken):  # this device only
            request.auth.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)

    def patch(self, request):
        """Save the profile (AC-11) and personal preferences (DR-04, DR-06)."""
        user = request.user
        before = {"name": user.full_name, "phone": user.phone}
        serializer = ProfileSerializer(user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        changed = [
            label
            for label, old in before.items()
            if old != (user.full_name if label == "name" else user.phone)
        ]
        if changed:
            record(user, AuditEntry.Category.USERS, "Changed own profile", ", ".join(changed))
        return Response(UserSerializer(user).data)


class ChangePasswordView(APIView):
    """AC-11: the current password is checked first. Every other device is signed out; this one
    stays signed in with the new token of the answer."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        form = ChangePasswordSerializer(data=request.data, context={"user": request.user})
        form.is_valid(raise_exception=True)
        request.user.set_password(form.validated_data["new_password"])
        request.user.save(update_fields=["password"])
        record(request.user, AuditEntry.Category.USERS, "Changed own password", request.user.email)
        token = renew_sign_in(request.user)
        return Response({"detail": "Your password is changed.", "token": token.key})


# ---------- AC-05 ----------


class PasswordResetRequestView(PublicAPIView):
    throttle_scope = "password_reset"

    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        services.send_password_reset(serializer.validated_data["email"])
        # Same answer whether or not the email is registered
        return Response(
            {
                "detail": "If this email belongs to a Cryonix account, a link to set a new "
                "password is on its way."
            }
        )


class PasswordResetConfirmView(PublicAPIView):
    throttle_scope = "password_reset"

    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]
        user.set_password(serializer.validated_data["new_password"])
        user.failed_sign_in_count = 0
        user.locked_until = None
        user.save(update_fields=["password", "failed_sign_in_count", "locked_until"])
        # Sign out everywhere: old sign-ins used the old password
        end_all_sign_ins(user)
        record(user, AuditEntry.Category.USERS, "Reset password by email", user.email)
        return Response({"detail": "Your password was changed. Sign in with the new password."})
