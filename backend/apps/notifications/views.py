from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import AccountRequest
from apps.accounts.permissions import IsDashboardUser
from apps.accounts.roles import Action, allowed_actions
from apps.lakes.reviews import count_waiting
from apps.organisations.services import active_valleys

from .serializers import NotificationSerializer

LATEST = 30


def _waiting(user):
    """Work that waits, for the numbers in the menu: {menu item: how many}. Only what this
    role may do."""
    counts, actions = {}, allowed_actions(user.role)
    if Action.REVIEW_LAKES in actions:
        counts["review"] = count_waiting(active_valleys(user))
    if Action.MANAGE_USERS in actions:
        counts["users"] = AccountRequest.objects.filter(
            status=AccountRequest.Status.WAITING
        ).count()
    return counts


class NotificationListView(APIView):
    """The signed-in user's latest notifications, how many are unread (the bell), and how much
    work waits (the menu)."""

    permission_classes = [IsDashboardUser]

    def get(self, request):
        notices = request.user.notifications.all()
        return Response(
            {
                "unread": notices.filter(read_at__isnull=True).count(),
                "waiting": _waiting(request.user),
                "results": NotificationSerializer(notices[:LATEST], many=True).data,
            }
        )


class NotificationReadView(APIView):
    """Mark one notification read (when it is opened). Only the user's own."""

    permission_classes = [IsDashboardUser]

    def post(self, request, pk):
        notice = get_object_or_404(request.user.notifications, pk=pk)
        if notice.read_at is None:
            notice.read_at = timezone.now()
            notice.save(update_fields=["read_at"])
        return Response(NotificationSerializer(notice).data)


class NotificationReadAllView(APIView):
    permission_classes = [IsDashboardUser]

    def post(self, request):
        count = request.user.notifications.filter(read_at__isnull=True).update(
            read_at=timezone.now()
        )
        return Response({"marked_read": count})
