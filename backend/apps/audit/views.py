import csv

from django.http import HttpResponse
from django.utils import timezone
from rest_framework import serializers
from rest_framework.generics import ListAPIView
from rest_framework.pagination import PageNumberPagination
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdmin

from .models import AuditEntry
from .serializers import AuditEntrySerializer


def _entries(request):
    """All entries, or one category (?category=settings). An unknown category is an error."""
    category = request.query_params.get("category", "")
    entries = AuditEntry.objects.all()
    if not category:
        return entries
    if category not in AuditEntry.Category.values:
        raise serializers.ValidationError({"category": ["Unknown category."]})
    return entries.filter(category=category)


class AuditPagination(PageNumberPagination):
    page_size = 50


class AuditLogView(ListAPIView):
    """Audit log page (Figma W25). System administrators only. Newest first, 50 per page."""

    permission_classes = [IsAdmin]
    serializer_class = AuditEntrySerializer
    pagination_class = AuditPagination

    def get_queryset(self):
        return _entries(self.request)


class AuditLogExportView(APIView):
    """The same entries as a CSV file (the Export button)."""

    permission_classes = [IsAdmin]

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
                    entry.actor_name,
                    entry.actor_role,
                    entry.category,
                    entry.action,
                    entry.target,
                    "yes" if entry.is_sample else "",
                ]
            )
        return response
