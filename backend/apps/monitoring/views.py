"""Lake and node details: the pages a notification opens (DR-04). Sample data in Sprint 1."""

from django.http import Http404
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import CanViewLakes, CanViewNetwork
from apps.organisations.services import can_see_valley
from apps.system_settings.services import load_settings

from . import services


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
        settings = load_settings()
        silent = services.node_is_silent(
            node, settings.node_report_minutes, settings.node_silent_after_missed
        )
        return Response(
            {
                **node,
                "silent_periods": [
                    {"start": start, "end": end} for start, end in node["silent_periods"]
                ],
                "is_silent": silent,
                "is_sample": services.IS_SAMPLE,
            }
        )
