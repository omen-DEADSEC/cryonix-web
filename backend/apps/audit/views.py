import csv

from django.db.models import Q
from django.http import HttpResponse
from django.utils import timezone
from rest_framework import serializers
from rest_framework.generics import ListAPIView
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import CanViewAuditLog
from apps.core.spreadsheets import safe_cell

from .models import AuditEntry
from .serializers import AuditEntrySerializer


class AuditFilter(serializers.Serializer):
    """Filters of the audit log (AC-10): by user, action and date."""

    category = serializers.ChoiceField(choices=AuditEntry.Category.choices, required=False)
    actor = serializers.IntegerField(required=False, min_value=1)
    q = serializers.CharField(required=False, max_length=100, help_text="Words in action or target")
    start = serializers.DateField(required=False)
    end = serializers.DateField(required=False)

    def validate(self, attrs):
        if attrs.get("start") and attrs.get("end") and attrs["start"] > attrs["end"]:
            raise serializers.ValidationError(
                {"end": ["The end date must be on or after the start date."]}
            )
        return attrs


def _entries(request):
    choice = AuditFilter(data=request.query_params)
    choice.is_valid(raise_exception=True)
    values = choice.validated_data
    entries = AuditEntry.objects.all()
    if "category" in values:
        entries = entries.filter(category=values["category"])
    if "actor" in values:
        entries = entries.filter(actor_id=values["actor"])
    if values.get("q"):
        entries = entries.filter(
            Q(action__icontains=values["q"]) | Q(target__icontains=values["q"])
        )
    if "start" in values:
        entries = entries.filter(created_at__date__gte=values["start"])
    if "end" in values:
        entries = entries.filter(created_at__date__lte=values["end"])
    return entries


class AuditPagination(PageNumberPagination):
    page_size = 50


class AuditLogView(ListAPIView):
    """Audit log page (Figma W25). Roles with "View audit log". Newest first, 50 per page."""

    permission_classes = [CanViewAuditLog]
    serializer_class = AuditEntrySerializer
    pagination_class = AuditPagination

    def get_queryset(self):
        return _entries(self.request)


class AuditLogExportView(APIView):
    """The same entries as a CSV file (the Export button)."""

    permission_classes = [CanViewAuditLog]

    def get(self, request):
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        stamp = timezone.localtime().strftime("%Y%m%d-%H%M")
        response["Content-Disposition"] = f'attachment; filename="cryonix-audit-log-{stamp}.csv"'
        writer = csv.writer(response)
        writer.writerow(["Time", "User", "Role", "Category", "Action", "Target", "Sample"])
        for entry in _entries(request).iterator():
            writer.writerow(
                [
                    timezone.localtime(entry.created_at).strftime("%Y-%m-%d %H:%M"),
                    safe_cell(entry.actor_name),
                    entry.actor_role,
                    entry.category,
                    safe_cell(entry.action),
                    safe_cell(entry.target),
                    "yes" if entry.is_sample else "",
                ]
            )
        return response


class AuditActorsView(APIView):
    """People who appear in the log, for the "User" filter."""

    permission_classes = [CanViewAuditLog]

    def get(self, request):
        actors = (
            AuditEntry.objects.filter(actor__isnull=False)
            .values("actor_id", "actor__full_name", "actor__email")
            .distinct()
            .order_by("actor__full_name", "actor__email")
        )
        return Response(
            [
                {"id": row["actor_id"], "name": row["actor__full_name"] or row["actor__email"]}
                for row in actors
            ]
        )
