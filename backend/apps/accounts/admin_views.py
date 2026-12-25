"""Users and roles (Figma W21, W22): AC-06 requests, AC-07 changes, AC-09 permission table."""

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import serializers, status
from rest_framework.generics import ListAPIView
from rest_framework.response import Response
from rest_framework.views import APIView

from . import administration
from .admin_serializers import (
    AccountSetupSerializer,
    ApproveSerializer,
    InviteSerializer,
    RejectSerializer,
    RequestRowSerializer,
    UserChangeSerializer,
    UserRowSerializer,
)
from .models import STAFF_ROLES, AccountRequest, Role, User
from .permissions import CanManageUsers
from .roles import ACTION_LABELS, allowed_actions


def _refused(error):
    return Response({error.field: [str(error)]}, status=status.HTTP_400_BAD_REQUEST)


class UserListView(ListAPIView):
    """Staff accounts, with search (?q=) and role filter (?role=). Community members use the app."""

    permission_classes = [CanManageUsers]
    serializer_class = UserRowSerializer
    pagination_class = None

    def get_queryset(self):
        users = (
            User.objects.filter(role__in=STAFF_ROLES)
            .select_related("organisation")
            .prefetch_related("organisation__valleys")
            .order_by("full_name", "email")
        )
        role = self.request.query_params.get("role")
        if role:
            users = users.filter(role=role)
        query = self.request.query_params.get("q", "").strip()
        if query:
            users = users.filter(Q(full_name__icontains=query) | Q(email__icontains=query))
        return users


class UserDetailView(APIView):
    """AC-07: change one user's role, organisation or on/off."""

    permission_classes = [CanManageUsers]

    def patch(self, request, pk):
        user = get_object_or_404(User, pk=pk, role__in=STAFF_ROLES)
        form = UserChangeSerializer(data=request.data, partial=True)
        form.is_valid(raise_exception=True)
        values = form.validated_data
        try:
            administration.change(
                request.user,
                user,
                role=values.get("role"),
                organisation=values.get("organisation", ...),
                is_active=values.get("is_active"),
            )
        except administration.AdministrationError as error:
            return _refused(error)
        return Response(UserRowSerializer(user).data)


class InviteView(APIView):
    """ "Invite user" on W21: the administrator makes the account directly."""

    permission_classes = [CanManageUsers]

    def post(self, request):
        form = InviteSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        try:
            user = administration.invite(request.user, **form.validated_data)
        except administration.AdministrationError as error:
            return _refused(error)
        return Response(UserRowSerializer(user).data, status=status.HTTP_201_CREATED)


class InviteAgainView(APIView):
    """AC-06: a new set-up link for an invited user whose link has ended."""

    permission_classes = [CanManageUsers]

    def post(self, request, pk):
        user = get_object_or_404(User, pk=pk, role__in=STAFF_ROLES)
        try:
            administration.invite_again(request.user, user)
        except administration.AdministrationError as error:
            return _refused(error)
        return Response(UserRowSerializer(user).data)


class RequestListView(ListAPIView):
    """AC-06: waiting requests with name and organisation (?status=approved|rejected for others)."""

    permission_classes = [CanManageUsers]
    serializer_class = RequestRowSerializer
    pagination_class = None

    def get_queryset(self):
        wanted = self.request.query_params.get("status", AccountRequest.Status.WAITING)
        if wanted not in AccountRequest.Status.values:
            raise serializers.ValidationError({"status": ["Unknown status."]})
        return AccountRequest.objects.filter(status=wanted).select_related("decided_by")


class ApproveView(APIView):
    permission_classes = [CanManageUsers]

    def post(self, request, pk):
        account_request = get_object_or_404(AccountRequest, pk=pk)
        form = ApproveSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        try:
            user = administration.approve(account_request, request.user, **form.validated_data)
        except administration.AdministrationError as error:
            return _refused(error)
        return Response(UserRowSerializer(user).data, status=status.HTTP_201_CREATED)


class RejectView(APIView):
    permission_classes = [CanManageUsers]

    def post(self, request, pk):
        account_request = get_object_or_404(AccountRequest, pk=pk)
        form = RejectSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        try:
            administration.reject(account_request, request.user, form.validated_data["reason"])
        except administration.AdministrationError as error:
            return _refused(error)
        return Response(RequestRowSerializer(account_request).data)


class RolesView(APIView):
    """AC-09, Figma W22: each role against each action, from the same table the server uses."""

    permission_classes = [CanManageUsers]

    def get(self, request):
        return Response(
            {
                "actions": [{"key": key, "label": label} for key, label in ACTION_LABELS.items()],
                "roles": [
                    {"key": role.value, "label": role.label, "allowed": allowed_actions(role)}
                    for role in Role
                ],
            }
        )


class AccountSetupView(APIView):
    """The link in the "your account is ready" email: choose a password (AC-06). Public."""

    permission_classes = []
    authentication_classes = []
    throttle_scope = "password_reset"

    invalid_link = "This link is not valid any more. Ask your administrator for a new one."

    def post(self, request):
        form = AccountSetupSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        user = administration.user_for_setup_token(form.validated_data["token"])
        if user is None:
            return Response({"token": [self.invalid_link]}, status=status.HTTP_400_BAD_REQUEST)
        try:
            validate_password(form.validated_data["new_password"], user)
        except DjangoValidationError as error:
            return Response({"new_password": list(error.messages)}, status=400)
        administration.complete_setup(user, form.validated_data["new_password"])
        return Response(
            {"detail": "Your password is set. You can sign in now.", "email": user.email}
        )
