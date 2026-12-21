from django.urls import path

from . import views

app_name = "valleys"

urlpatterns = [
    path("", views.ValleyListView.as_view(), name="list"),
]
