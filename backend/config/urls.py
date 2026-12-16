from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("apps.core.urls")),
    path("api/public/", include("apps.places.urls")),
    path("api/accounts/", include("apps.accounts.urls")),
    path("api/auth/", include("apps.accounts.auth_urls")),
]
