from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import CanChangeSettings

from .changes import save_settings
from .serializers import SystemSettingsSerializer
from .services import load_settings


class SystemSettingsView(APIView):
    """Settings page (Figma W24). Roles with "Change settings and thresholds"."""

    permission_classes = [CanChangeSettings]

    def get(self, request):
        return Response(SystemSettingsSerializer(load_settings()).data)

    def put(self, request):
        settings = load_settings()
        serializer = SystemSettingsSerializer(settings, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        entries = save_settings(settings, serializer.validated_data, request.user)
        settings.refresh_from_db()
        return Response({**SystemSettingsSerializer(settings).data, "changes_logged": len(entries)})
