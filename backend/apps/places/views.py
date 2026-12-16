from rest_framework.generics import ListAPIView
from rest_framework.permissions import AllowAny

from .models import Village
from .serializers import VillageSerializer


class VillageListView(ListAPIView):
    """Villages a community member can choose at sign-up (AC-03). Public."""

    permission_classes = [AllowAny]
    authentication_classes = []
    serializer_class = VillageSerializer
    pagination_class = None
    queryset = Village.objects.select_related("valley").filter(valley__is_pilot=True)
