"""API of the community app (CA-01 to CA-10). See docs/community-api.md.

No sign-in: warnings must reach everybody, so the app works without an account. The server
only learns which village was chosen.
"""

from django.shortcuts import get_object_or_404
from django.utils.cache import get_conditional_response
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.monitoring.services import IS_SAMPLE
from apps.places.models import Village
from apps.places.serializers import VillageSerializer

from .alerts import alert_history, village_status
from .bundle import etag_of, village_bundle
from .evacuation import village_route
from .lakes import CHECKED_TEXT, village_lakes
from .models import PushDevice
from .serializers import PushDeviceSerializer, TokenSerializer
from .shelters import village_shelters


class PublicView(APIView):
    """Open to everybody. No authentication, so a token that has ended never blocks a warning."""

    permission_classes = [AllowAny]
    authentication_classes = []


class VillageView(PublicView):
    """Answers with `data(village)` for a village of an active valley, otherwise 404."""

    @staticmethod
    def village(pk):
        villages = Village.objects.select_related("valley").filter(valley__is_pilot=True)
        return get_object_or_404(villages, pk=pk)

    def get(self, request, pk):
        return Response(self.data(self.village(pk)))

    def data(self, village):
        raise NotImplementedError


class VillageStatusView(VillageView):
    """CA-02: the alert level on the home screen."""

    def data(self, village):
        return {"village": VillageSerializer(village).data, **village_status(village)}


class VillageRouteView(VillageView):
    """CA-04: the walking route to the safe point."""

    def data(self, village):
        return village_route(village)


class VillageBundleView(VillageView):
    """CA-05: everything the phone keeps for the time without internet."""

    def get(self, request, pk):
        bundle = village_bundle(self.village(pk))
        etag = etag_of(bundle)
        response = Response(bundle, headers={"ETag": etag, "Cache-Control": "no-cache"})
        return get_conditional_response(request, etag=etag, response=response)


class VillageSheltersView(VillageView):
    """CA-06: shelters near the village with their free places."""

    def data(self, village):
        return {"results": village_shelters(village), "is_sample": IS_SAMPLE}


class VillageLakesView(VillageView):
    """CA-08: the lakes above the village in simple words."""

    def data(self, village):
        return {"results": village_lakes(village), "text": CHECKED_TEXT, "is_sample": IS_SAMPLE}


class VillageAlertsView(VillageView):
    """CA-07 and CA-10: past alerts of the village, with the All clear of each."""

    def data(self, village):
        return {"results": alert_history(village), "is_sample": IS_SAMPLE}


class PushDeviceView(PublicView):
    """CA-03: the phone tells its Firebase token and its village. Called at every start of the
    app and when the village or the token changes; the same phone stays one row."""

    throttle_scope = "push_device"

    def put(self, request):
        form = PushDeviceSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        values = dict(form.validated_data)
        _device, created = PushDevice.objects.update_or_create(
            token=values.pop("token"), defaults=values
        )
        return Response(
            {"detail": f"This phone receives the alerts of {values['village'].name}."},
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class PushDeviceRemoveView(PublicView):
    """CA-03: no more alerts on this phone. A POST, because the token must not be in the URL."""

    throttle_scope = "push_device"

    def post(self, request):
        form = TokenSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        PushDevice.objects.filter(token=form.validated_data["token"]).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
