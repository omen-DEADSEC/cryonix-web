"""Dashboard data for one valley (DR-01 overview and its detail pages) and the lake and node
pages a notification opens (DR-04). Sample data in Sprint 1."""

from django.http import Http404
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import (
    CanManageShelters,
    CanViewExposure,
    CanViewLakes,
    CanViewNetwork,
)
from apps.organisations.services import can_see_valley
from apps.system_settings.services import load_settings

from . import services
from .overview import overview
from .serializers import ValleyQuerySerializer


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
    permission_classes = [CanViewLakes]

    def rows(self, valley_name, settings):
        return sorted(services.lakes(valley_name), key=lambda lake: lake["hazard_rank"])


class AlertListView(ValleyDataView):
    permission_classes = [CanViewLakes]

    def rows(self, valley_name, settings):
        return services.all_alerts(valley_name)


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
    permission_classes = [CanViewLakes]

    def get(self, request, code):
        lake = services.get_lake(code)
        if lake is None or not can_see_valley(request.user, lake["valley"]):
            raise Http404
        return Response({**lake, "is_sample": services.IS_SAMPLE})


class NodeDetailView(APIView):
    permission_classes = [CanViewNetwork]

    def get(self, request, code):
        node = services.get_node(code)
        if node is None or not can_see_valley(request.user, node["valley"]):
            raise Http404
        return Response({**_node_row(node, load_settings()), "is_sample": services.IS_SAMPLE})
