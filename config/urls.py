from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("apps.core.urls")),
    path("api/public/", include("apps.places.urls")),
    path("api/accounts/", include("apps.accounts.urls")),
    path("api/auth/", include("apps.accounts.auth_urls")),
    # Community app, open to everybody (CA-01 to CA-10)
    path("api/community/", include("apps.community.urls")),
    # Dashboard (signed-in staff)
    path("api/valleys/", include("apps.places.dashboard_urls")),
    path("api/monitoring/", include("apps.monitoring.urls")),
    path("api/reports/", include("apps.reports.urls")),
    path("api/notifications/", include("apps.notifications.urls")),
    path("api/settings/", include("apps.system_settings.urls")),
    path("api/audit-log/", include("apps.audit.urls")),
    # Administration (AC-06 to AC-09)
    path("api/users/", include("apps.accounts.admin_urls")),
    path("api/organisations/", include("apps.organisations.urls")),
]
