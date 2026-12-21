"""Authorities and partner organisations, and the valleys each one can see (AC-08, Figma W23)."""

from django.db import models


class Organisation(models.Model):
    class Kind(models.TextChoices):
        AUTHORITY = "authority", "Authority"
        PARTNER = "partner", "Partner organisation"
        SYSTEM = "system", "System administration"

    name = models.CharField(max_length=150, unique=True)
    kind = models.CharField("type", max_length=10, choices=Kind.choices)
    valleys = models.ManyToManyField("places.Valley", related_name="organisations")
    can_send_alerts = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name
