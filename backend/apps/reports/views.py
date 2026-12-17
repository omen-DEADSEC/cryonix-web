from django.http import Http404, HttpResponse
from django.utils.text import slugify
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import CanDownloadReports
from apps.monitoring.services import IS_SAMPLE

from .catalogue import REPORTS
from .files import as_csv, as_pdf
from .serializers import ReportRequestSerializer

CONTENT_TYPES = {"pdf": "application/pdf", "csv": "text/csv; charset=utf-8"}


class ReportListView(APIView):
    """The report cards on the Reports page."""

    permission_classes = [CanDownloadReports]

    def get(self, request):
        return Response(
            [
                {
                    "key": report.key,
                    "title": report.title,
                    "description": report.description,
                    "uses_dates": report.uses_dates,
                }
                for report in REPORTS.values()
            ]
        )


class ReportDownloadView(APIView):
    """One report for a valley and date range, as PDF or CSV.

    Query: ?valley=<id>&start=YYYY-MM-DD&end=YYYY-MM-DD&file_type=pdf|csv
    ("format" is reserved by Django REST framework, hence "file_type").
    """

    permission_classes = [CanDownloadReports]

    def get(self, request, key):
        report = REPORTS.get(key)
        if report is None:
            raise Http404
        choice = ReportRequestSerializer(data=request.query_params, context={"request": request})
        choice.is_valid(raise_exception=True)
        valley, start, end, file_type = (
            choice.validated_data[name] for name in ("valley", "start", "end", "file_type")
        )

        rows = report.rows(valley.name, start, end)
        if file_type == "csv":
            content = as_csv(report, rows)
        else:
            period = f"{start:%d %b %Y} to {end:%d %b %Y}"
            if not report.uses_dates:
                period += " (current plan)"
            subtitle = f"{valley.name} valley ({valley.district}) · {period}"
            content = as_pdf(report, rows, subtitle, IS_SAMPLE)

        name = f"cryonix-{report.key}-{slugify(valley.name)}-{start}-{end}.{file_type}"
        response = HttpResponse(content, content_type=CONTENT_TYPES[file_type])
        response["Content-Disposition"] = f'attachment; filename="{name}"'
        return response
