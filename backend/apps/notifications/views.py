from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsDashboardUser

from .serializers import NotificationSerializer

LATEST = 30


class NotificationListView(APIView):
    """The signed-in user's latest notifications and how many are unread (the bell)."""

    permission_classes = [IsDashboardUser]

    def get(self, request):
        notices = request.user.notifications.all()
        return Response(
            {
                "unread": notices.filter(read_at__isnull=True).count(),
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
