"""Settings for automated tests (pytest). Same as local, but fully isolated."""

from .local import *  # noqa: F403

# Emails are kept in memory (django.core.mail.outbox) instead of printed
MAILERS = {"default": {"BACKEND": "django.core.mail.backends.locmem.EmailBackend"}}

FRONTEND_URL = "https://frontend.test"
SMS_BACKEND = "console"
