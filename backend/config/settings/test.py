"""Settings for automated tests (pytest). Same as local, but faster and fully isolated."""

from .local import *  # noqa: F403

# Fast password hashing: tests create many users
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

# Emails are kept in memory (django.core.mail.outbox) instead of printed
MAILERS = {"default": {"BACKEND": "django.core.mail.backends.locmem.EmailBackend"}}

FRONTEND_URL = "http://testserver-frontend"
SMS_BACKEND = "console"
