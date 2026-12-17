from django.urls import path

from . import views

app_name = "monitoring"

urlpatterns = [
    path("lakes/<str:code>/", views.LakeDetailView.as_view(), name="lake"),
    path("nodes/<str:code>/", views.NodeDetailView.as_view(), name="node"),
]
