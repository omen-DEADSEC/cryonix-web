"""Dashboard data for one valley (DR-01 overview and its detail pages) and the lake and node
pages a notification opens (DR-04). Lakes come from apps/lakes, the rest is sample data."""

from django.http import Http404
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import (
    CanManageShelters,
    CanReviewLakes,
    CanViewExposure,
    CanViewLakes,
    CanViewNetwork,
)
from apps.lakes.models import Lake, LakeFlag
from apps.lakes.reviews import ReviewError, decide, open_flag, past_reviews, review_queue
from apps.lakes.services import image_status, lake_details, lake_rows
from apps.lakes.weather import weather_card
from apps.organisations.services import active_valleys, can_see_valley
from apps.system_settings.services import load_settings

from . import services
from .overview import overview
from .serializers import ReviewSerializer, ValleyQuerySerializer


def _node_row(node, settings):
    silent = services.node_is_silent(
        node, settings.node_report_minutes, settings.node_silent_after_missed
    )
    return {
        **node,
        "silent_periods": [{"start": start, "end": end} for start, end in node["silent_periods"]],
        "is_silent": silent,
    }


class ValleyDataView(APIView):
    """GET ?valley=<id>: the subclass's `rows(valley_name, settings)` for a valley the user
    may see. Subclasses set `permission_classes` and define `rows`."""

    def get(self, request):
        query = ValleyQuerySerializer(data=request.query_params, context={"request": request})
        query.is_valid(raise_exception=True)
        valley_name = query.validated_data["valley"].name
        return Response(
            {
                "valley": valley_name,
                "results": self.rows(valley_name, load_settings()),
                "is_sample": services.IS_SAMPLE,
            }
        )


class OverviewView(ValleyDataView):
    """DR-01: lakes by level, active alerts, people at risk, shelters and node health."""

    permission_classes = [CanViewLakes]

    def rows(self, valley_name, settings):
        return overview(valley_name, settings)


class LakeListView(ValleyDataView):
    """LM-04: the lakes of one valley, or of every valley the user may see (`?valley=all`)."""

    permission_classes = [CanViewLakes]

    def get(self, request):
        if request.query_params.get("valley") != "all":
            return super().get(request)
        rows = lake_rows(valley__in=active_valleys(request.user))
        return Response({"valley": None, "results": rows, "is_sample": services.IS_SAMPLE})

    def rows(self, valley_name, settings):
        return services.lakes(valley_name)


class AlertListView(ValleyDataView):
    permission_classes = [CanViewLakes]

    def rows(self, valley_name, settings):
        return services.alerts_with_lakes(valley_name)


class ExposureView(ValleyDataView):
    permission_classes = [CanViewExposure]

    def rows(self, valley_name, settings):
        return services.exposure(valley_name)


class ShelterListView(ValleyDataView):
    permission_classes = [CanManageShelters]

    def rows(self, valley_name, settings):
        return services.shelters(valley_name, settings.shelter_filling_percent)


class NodeListView(ValleyDataView):
    permission_classes = [CanViewNetwork]

    def rows(self, valley_name, settings):
        return [_node_row(node, settings) for node in services.nodes(valley_name)]


class LakeDetailView(APIView):
    """LM-05: one lake with its area history, latest images with outlines, and notes."""

    permission_classes = [CanViewLakes]

    def get(self, request, code):
        lake = services.get_lake(code)
        if lake is None or not can_see_valley(request.user, lake["valley"]):
            raise Http404
        saved = Lake.objects.get(code=code)
        return Response(
            {
                **lake,
                **lake_details(code),
                "open_flag": open_flag(saved),
                "reviews": past_reviews(saved),
                "weather": weather_card(saved),
            }
        )


class ReviewQueueView(APIView):
    """LM-06, LM-07: the flagged lakes that wait for an officer, of every valley the user may
    see, so that none is missed."""

    permission_classes = [CanReviewLakes]

    def get(self, request):
        return Response({"results": review_queue(active_valleys(request.user))})


class ReviewView(APIView):
    """LM-07: POST {"decision": "confirm" | "reject", "note": "..."} for one flag."""

    permission_classes = [CanReviewLakes]

    def post(self, request, pk):
        flag = get_object_or_404(LakeFlag.objects.select_related("lake__valley"), pk=pk)
        if not can_see_valley(request.user, flag.lake.valley.name):
            raise Http404
        form = ReviewSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        confirm = form.validated_data["decision"] == ReviewSerializer.CONFIRM
        try:
            lake = decide(pk, request.user, confirm, form.validated_data["note"])
        except ReviewError as error:
            return Response({"detail": str(error)}, status=status.HTTP_409_CONFLICT)
        return Response({"lake": lake.code, "level": lake.level})


class ImageStatusView(APIView):
    """LM-01: satellite image downloads for the system status page."""

    permission_classes = [CanViewNetwork]

    def get(self, request):
        return Response(image_status(active_valleys(request.user)))


class NodeDetailView(APIView):
    permission_classes = [CanViewNetwork]

    def get(self, request, code):
        node = services.get_node(code)
        if node is None or not can_see_valley(request.user, node["valley"]):
            raise Http404
        return Response({**_node_row(node, load_settings()), "is_sample": services.IS_SAMPLE})
