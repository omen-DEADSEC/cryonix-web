"""Audit log: who did what, and when (Figma W25). DR-05 writes every settings change here."""

from django.conf import settings
from django.db import models


class AuditEntry(models.Model):
    class Category(models.TextChoices):
        ALERTS = "alerts", "Alerts"
        LEVELS = "levels", "Levels"
        USERS = "users", "Users"
        SETTINGS = "settings", "Settings"

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    # The user may be switched off later; name and role are copied so the entry stays readable
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    actor_name = models.CharField(max_length=150)
    actor_role = models.CharField(max_length=20)
    category = models.CharField(max_length=10, choices=Category.choices, db_index=True)
    action = models.CharField(max_length=200)
    target = models.CharField(max_length=200)
    details = models.JSONField(default=dict, blank=True)
    # Rows copied from the Figma design until other stories write real entries (Sprint 1)
    is_sample = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name_plural = "audit entries"

    def __str__(self):
        return f"{self.created_at:%Y-%m-%d %H:%M} {self.actor_name}: {self.action} ({self.target})"
