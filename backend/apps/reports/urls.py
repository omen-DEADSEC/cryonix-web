from django.urls import path

from . import views

app_name = "reports"

urlpatterns = [
    path("", views.ReportListView.as_view(), name="list"),
    path("<slug:key>/", views.ReportDownloadView.as_view(), name="download"),
]
