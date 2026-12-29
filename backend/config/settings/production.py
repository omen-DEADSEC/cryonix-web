"""Settings for the AWS servers (qa, staging and production namespaces in Kubernetes)."""

from .base import *  # noqa: F403
from .base import env

DEBUG = False

# Static files are collected into the image and served by WhiteNoise with cache-friendly names
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}

# The AWS load balancer and ingress-nginx sit in front of Django and pass the original scheme
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
USE_X_FORWARDED_HOST = True

# Keep database connections open between requests; a new one costs several round trips.
# At most 2 workers x 4 threads for each pod (backend/Dockerfile); PostgreSQL allows 100.
DATABASES["default"]["CONN_MAX_AGE"] = 60  # noqa: F405
DATABASES["default"]["CONN_HEALTH_CHECKS"] = True  # noqa: F405

# The API answers go straight from Django through the Gateway, so Django compresses them
MIDDLEWARE.insert(1, "django.middleware.gzip.GZipMiddleware")  # noqa: F405

# Turn these on (DJANGO_HTTPS=True) once the site has a domain and an HTTPS certificate.
HTTPS = env.bool("DJANGO_HTTPS", default=False)
SECURE_SSL_REDIRECT = HTTPS
SECURE_REDIRECT_EXEMPT = [r"^api/health/"]  # Kubernetes probes use plain HTTP inside the cluster
SESSION_COOKIE_SECURE = HTTPS
CSRF_COOKIE_SECURE = HTTPS
SECURE_HSTS_SECONDS = 60 * 60 * 24 * 30 if HTTPS else 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = HTTPS
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
