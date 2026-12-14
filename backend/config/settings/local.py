"""Settings for running on a developer's computer."""

from .base import *  # noqa: F403

DEBUG = True

# Emails are printed in the backend container's log instead of being sent
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
