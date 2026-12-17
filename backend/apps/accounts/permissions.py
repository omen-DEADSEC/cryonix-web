"""Role-based permissions for the dashboard API.

The menu in the web app only hides what a role cannot use; these classes are what
actually protects each endpoint.
"""

from rest_framework.permissions import BasePermission

from .models import STAFF_ROLES, Role


class _HasRole(BasePermission):
    allowed_roles = ()
    message = "Your role does not allow this."

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.role in self.allowed_roles)


class IsDashboardUser(_HasRole):
    """System administrators, authority officers and organisation staff."""

    allowed_roles = STAFF_ROLES


class IsOfficerOrAdmin(_HasRole):
    allowed_roles = (Role.ADMIN, Role.OFFICER)


class IsAdmin(_HasRole):
    allowed_roles = (Role.ADMIN,)
