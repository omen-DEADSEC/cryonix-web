from django.urls import path

from . import views

app_name = "community"

urlpatterns = [
    path("villages/<int:pk>/", views.VillageBundleView.as_view(), name="bundle"),
    path("villages/<int:pk>/status/", views.VillageStatusView.as_view(), name="status"),
    path("villages/<int:pk>/route/", views.VillageRouteView.as_view(), name="route"),
    path("villages/<int:pk>/shelters/", views.VillageSheltersView.as_view(), name="shelters"),
    path("villages/<int:pk>/lakes/", views.VillageLakesView.as_view(), name="lakes"),
    path("villages/<int:pk>/alerts/", views.VillageAlertsView.as_view(), name="alerts"),
    path("devices/", views.PushDeviceView.as_view(), name="devices"),
    path("devices/remove/", views.PushDeviceRemoveView.as_view(), name="device-remove"),
]
