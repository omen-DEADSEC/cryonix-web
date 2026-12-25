from django.urls import path

from . import admin_views

app_name = "users"

urlpatterns = [
    path("", admin_views.UserListView.as_view(), name="list"),
    path("<int:pk>/", admin_views.UserDetailView.as_view(), name="detail"),
    path("<int:pk>/invite-again/", admin_views.InviteAgainView.as_view(), name="invite-again"),
    path("invite/", admin_views.InviteView.as_view(), name="invite"),
    path("roles/", admin_views.RolesView.as_view(), name="roles"),
    path("requests/", admin_views.RequestListView.as_view(), name="requests"),
    path("requests/<int:pk>/approve/", admin_views.ApproveView.as_view(), name="approve"),
    path("requests/<int:pk>/reject/", admin_views.RejectView.as_view(), name="reject"),
]
