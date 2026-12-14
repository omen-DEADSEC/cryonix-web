"""Celery app for background jobs (sending alerts, scheduled satellite downloads)."""

import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.local")

app = Celery("cryonix")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()
