from django.urls import path

from . import views

app_name = "core"

urlpatterns = [
    path("public/about/", views.about, name="about"),
    path("health/", views.health, name="health"),
    path("health/live/", views.live, name="live"),
]
