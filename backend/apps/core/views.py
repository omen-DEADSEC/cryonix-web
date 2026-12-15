"""Health checks for Kubernetes probes, the load balancer and the React start page.

/api/health/live/  liveness: is the Django process answering? No database call, so a
                   database outage never makes Kubernetes restart healthy pods.
/api/health/       readiness: can this pod serve requests? Needs the database (PostGIS).
                   Also reports the model service, for information only: a model outage
                   does not take the backend out of the load balancer.
"""

import json
import urllib.request

from django.conf import settings
from django.db import connection
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


def _check_database():
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT PostGIS_Lib_Version()")
            return {"ok": True, "postgis": cursor.fetchone()[0]}
    except Exception as exc:  # report the problem instead of crashing
        return {"ok": False, "error": str(exc)}


def _check_model_service():
    url = settings.MODEL_SERVICE_URL.rstrip("/") + "/health"
    try:
        with urllib.request.urlopen(url, timeout=2) as reply:  # noqa: S310 (internal URL)
            return {"ok": reply.status == 200, **json.loads(reply.read())}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


@api_view(["GET"])
@permission_classes([AllowAny])
def live(request):
    return Response({"service": "backend", "status": "ok"})


@api_view(["GET"])
@permission_classes([AllowAny])
def health(request):
    database = _check_database()
    model_service = _check_model_service()
    status = 200 if database["ok"] else 503
    return Response(
        {
            "service": "backend",
            "status": "ok" if status == 200 else "degraded",
            "database": database,
            "model_service": model_service,
        },
        status=status,
    )
