from django.urls import path

from . import views

app_name = "audit"

urlpatterns = [
    path("", views.AuditLogView.as_view(), name="list"),
    path("export/", views.AuditLogExportView.as_view(), name="export"),
    path("actors/", views.AuditActorsView.as_view(), name="actors"),
]
