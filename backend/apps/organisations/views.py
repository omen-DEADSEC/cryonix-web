from django.db import transaction
from django.db.models import Count
from rest_framework.generics import ListCreateAPIView, RetrieveUpdateAPIView

from apps.accounts.permissions import CanManageUsers
from apps.audit.models import AuditEntry
from apps.audit.services import record

from .models import Organisation
from .serializers import OrganisationSerializer


def _queryset():
    return Organisation.objects.annotate(user_count=Count("members")).prefetch_related("valleys")


def _log(user, action, organisation):
    valleys = ", ".join(organisation.valleys.order_by("name").values_list("name", flat=True))
    record(
        user,
        AuditEntry.Category.USERS,
        action,
        f"{organisation.name} · {valleys}",
        {"organisation": organisation.pk},
    )


class OrganisationListView(ListCreateAPIView):
    """Organisations page (Figma W23). Roles that manage users and organisations."""

    permission_classes = [CanManageUsers]
    serializer_class = OrganisationSerializer
    pagination_class = None

    def get_queryset(self):
        return _queryset()

    @transaction.atomic
    def perform_create(self, serializer):
        _log(self.request.user, "Added organisation", serializer.save())


class OrganisationDetailView(RetrieveUpdateAPIView):
    permission_classes = [CanManageUsers]
    serializer_class = OrganisationSerializer
    http_method_names = ["get", "put", "patch"]

    def get_queryset(self):
        return _queryset()

    @transaction.atomic
    def perform_update(self, serializer):
        _log(self.request.user, "Changed organisation", serializer.save())
