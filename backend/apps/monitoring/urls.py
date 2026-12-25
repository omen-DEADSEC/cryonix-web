from django.urls import path

from . import views

app_name = "monitoring"

urlpatterns = [
    path("overview/", views.OverviewView.as_view(), name="overview"),
    path("lakes/", views.LakeListView.as_view(), name="lakes"),
    path("lakes/<str:code>/", views.LakeDetailView.as_view(), name="lake"),
    path("reviews/", views.ReviewQueueView.as_view(), name="reviews"),
    path("reviews/<int:pk>/", views.ReviewView.as_view(), name="review"),
    path("images/", views.ImageStatusView.as_view(), name="images"),
    path("alerts/", views.AlertListView.as_view(), name="alerts"),
    path("exposure/", views.ExposureView.as_view(), name="exposure"),
    path("shelters/", views.ShelterListView.as_view(), name="shelters"),
    path("nodes/", views.NodeListView.as_view(), name="nodes"),
    path("nodes/<str:code>/", views.NodeDetailView.as_view(), name="node"),
]
