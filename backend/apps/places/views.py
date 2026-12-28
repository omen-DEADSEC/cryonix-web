from django.db.models import Count
from rest_framework.generics import ListAPIView
from rest_framework.permissions import AllowAny

from apps.accounts.permissions import IsDashboardUser
from apps.organisations.services import visible_valleys

from .models import Village
from .serializers import ValleySerializer, VillageSerializer


class VillageListView(ListAPIView):
    """Villages a community member can choose at sign-up (AC-03) and at the first start of the
    app (CA-01). Public."""

    permission_classes = [AllowAny]
    authentication_classes = []
    serializer_class = VillageSerializer
    pagination_class = None
    queryset = Village.objects.select_related("valley").filter(valley__is_pilot=True)


class ValleyListView(ListAPIView):
    """All valleys with their village count, for signed-in dashboard users.

    Pilot (active) valleys are the ones Cryonix monitors now; admins switch them in Settings.
    """

    permission_classes = [IsDashboardUser]
    serializer_class = ValleySerializer
    pagination_class = None

    def get_queryset(self):
        # Organisation staff see their organisation's valleys only (AC-08)
        return (
            visible_valleys(self.request.user)
            .annotate(village_count=Count("villages"))
            .order_by("name")
        )
