"""Which valleys a user can see (AC-08).

System administrators and authority officers see every valley. Organisation staff see only the
valleys of their organisation, and none without an organisation. Every endpoint that returns
valley data filters through `visible_valleys`.
"""

from apps.accounts.models import Role
from apps.places.models import Valley


def sees_all_valleys(user):
    return user.role in (Role.ADMIN, Role.OFFICER)


def visible_valleys(user):
    if sees_all_valleys(user):
        return Valley.objects.all()
    if user.organisation_id is None:
        return Valley.objects.none()
    return Valley.objects.filter(organisations=user.organisation_id)


def active_valleys(user):
    """The visible valleys that Cryonix monitors now (the switch on the Settings page). The
    dashboard shows only these; `visible_valleys` also has the ones that are switched off, for
    the Settings page itself."""
    return visible_valleys(user).filter(is_pilot=True)


def can_see_valley(user, valley_name):
    return active_valleys(user).filter(name=valley_name).exists()
