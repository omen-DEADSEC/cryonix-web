"""Health check: used by the React test page now, and by AWS load balancers later."""

from django.db import connection
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


@api_view(["GET"])
@permission_classes([AllowAny])
def health(request):
    database = {"ok": False}
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT PostGIS_Lib_Version()")
            database = {"ok": True, "postgis": cursor.fetchone()[0]}
    except Exception as exc:  # report the problem instead of crashing
        database = {"ok": False, "error": str(exc)}

    status = 200 if database["ok"] else 503
    return Response(
        {
            "service": "backend",
            "status": "ok" if status == 200 else "degraded",
            "database": database,
        },
        status=status,
    )
