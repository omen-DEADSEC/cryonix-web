from django.urls import path

from . import views

app_name = "community"

urlpatterns = [
    path("villages/<int:pk>/", views.VillageBundleView.as_view(), name="bundle"),
    path("villages/<int:pk>/status/", views.VillageStatusView.as_view(), name="status"),
    path("villages/<int:pk>/route/", views.VillageRouteView.as_view(), name="route"),
    path("devices/", views.PushDeviceView.as_view(), name="devices"),
    path("devices/remove/", views.PushDeviceRemoveView.as_view(), name="device-remove"),
]
