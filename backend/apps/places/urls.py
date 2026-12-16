from django.urls import path

from . import views

app_name = "places"

urlpatterns = [
    path("villages/", views.VillageListView.as_view(), name="villages"),
]
