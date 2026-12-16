"""Valleys and villages that Cryonix covers.

A valley groups the villages that share one river and one set of glacial lakes. Pilot valleys
are the ones in the current pilot; the public page (AC-01) lists them and community members
choose their village at sign-up (AC-03).
"""

from django.contrib.gis.db import models


class Valley(models.Model):
    name = models.CharField(max_length=100, unique=True)
    district = models.CharField(max_length=100)
    is_pilot = models.BooleanField(default=False, help_text="Shown on the public page")
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Village(models.Model):
    valley = models.ForeignKey(Valley, on_delete=models.PROTECT, related_name="villages")
    name = models.CharField(max_length=100)
    location = models.PointField(geography=True, null=True, blank=True)

    class Meta:
        ordering = ["valley__name", "name"]
        constraints = [
            models.UniqueConstraint(fields=["valley", "name"], name="unique_village_in_valley"),
        ]

    def __str__(self):
        return f"{self.name} ({self.valley.name})"
