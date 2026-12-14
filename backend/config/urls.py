from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("apps.core.urls")),
    # Add each module's API here, e.g. path("api/accounts/", include("apps.accounts.urls")),
]
