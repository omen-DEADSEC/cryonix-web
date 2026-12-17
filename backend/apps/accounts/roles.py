"""What each role may do (AC-09, Figma W22 "Roles and permissions").

This table is the one place that decides access. The server checks it on every request
(`permissions.can`), the web menus are built from it (the user's `permissions` list), and the
Roles and permissions page shows it. Change a role's access here, nowhere else.
"""

from .models import Role


class Action:
    VIEW_LAKES = "view_lakes"
    REVIEW_LAKES = "review_lakes"
    VIEW_EXPOSURE = "view_exposure"
    PLAN_EVACUATION = "plan_evacuation"
    MANAGE_SHELTERS = "manage_shelters"
    CREATE_ALERTS = "create_alerts"
    VIEW_NETWORK = "view_network"
    DOWNLOAD_REPORTS = "download_reports"
    MANAGE_USERS = "manage_users"
    CHANGE_SETTINGS = "change_settings"
    VIEW_AUDIT_LOG = "view_audit_log"


# In the order of the table on the Roles and permissions page
ACTION_LABELS = {
    Action.VIEW_LAKES: "View lakes, maps and levels",
    Action.REVIEW_LAKES: "Review and confirm flagged lakes",
    Action.VIEW_EXPOSURE: "View flood scenarios and exposure",
    Action.PLAN_EVACUATION: "Plan evacuation and assembly points",
    Action.MANAGE_SHELTERS: "Manage shelters and counters",
    Action.CREATE_ALERTS: "Create and cancel alerts",
    Action.VIEW_NETWORK: "View delivery and network health",
    Action.DOWNLOAD_REPORTS: "Download reports",
    Action.MANAGE_USERS: "Manage users, roles and organisations",
    Action.CHANGE_SETTINGS: "Change settings and thresholds",
    Action.VIEW_AUDIT_LOG: "View audit log",
}

_FIELD_WORK = {
    Action.VIEW_LAKES,
    Action.VIEW_EXPOSURE,
    Action.PLAN_EVACUATION,
    Action.MANAGE_SHELTERS,
    Action.VIEW_NETWORK,
    Action.DOWNLOAD_REPORTS,
}

PERMISSIONS = {
    Role.ADMIN: frozenset(ACTION_LABELS),
    Role.OFFICER: frozenset(
        _FIELD_WORK | {Action.REVIEW_LAKES, Action.CREATE_ALERTS, Action.VIEW_AUDIT_LOG}
    ),
    Role.STAFF: frozenset(_FIELD_WORK),
    Role.COMMUNITY: frozenset({Action.VIEW_LAKES}),
}


def allowed_actions(role):
    """The actions of one role, in table order."""
    granted = PERMISSIONS.get(role, frozenset())
    return [action for action in ACTION_LABELS if action in granted]


def may(user, action):
    return bool(user and user.is_authenticated and user.is_active) and action in PERMISSIONS.get(
        user.role, ()
    )
