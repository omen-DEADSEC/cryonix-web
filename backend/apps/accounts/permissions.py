"""Permission classes for the dashboard API.

Access follows the role table in `roles.py` (AC-09). The menus in the web app only hide what a
role may not do; these classes are what actually refuse it.
"""

from rest_framework.permissions import BasePermission

from .models import STAFF_ROLES
from .roles import Action, may


class IsDashboardUser(BasePermission):
    """Signed-in system administrators, authority officers and organisation staff."""

    message = "Sign in with a staff account."

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.role in STAFF_ROLES)


def can(action):
    """Permission class that allows dashboard users whose role may do `action`."""

    class _Can(IsDashboardUser):
        message = "Your role does not allow this."

        def has_permission(self, request, view):
            return super().has_permission(request, view) and may(request.user, action)

    _Can.__name__ = f"Can_{action}"
    _Can.__qualname__ = _Can.__name__
    return _Can


# Shorthands used across the apps
CanManageUsers = can(Action.MANAGE_USERS)
CanChangeSettings = can(Action.CHANGE_SETTINGS)
CanViewAuditLog = can(Action.VIEW_AUDIT_LOG)
CanDownloadReports = can(Action.DOWNLOAD_REPORTS)
CanViewLakes = can(Action.VIEW_LAKES)
CanReviewLakes = can(Action.REVIEW_LAKES)
CanViewNetwork = can(Action.VIEW_NETWORK)
CanViewExposure = can(Action.VIEW_EXPOSURE)
CanManageShelters = can(Action.MANAGE_SHELTERS)
