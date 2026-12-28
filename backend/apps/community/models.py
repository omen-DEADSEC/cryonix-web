"""Phones that receive push alerts (CA-03).

A phone needs no account: it is known only by the token that Firebase gives to the installed
app, and by the village that was chosen on it. No name, number or position is stored.
"""

from django.db import models

TOKEN_LENGTH = 512


class PushDevice(models.Model):
    class Platform(models.TextChoices):
        ANDROID = "android", "Android"
        IOS = "ios", "iOS"

    token = models.CharField(max_length=TOKEN_LENGTH, unique=True)
    platform = models.CharField(max_length=10, choices=Platform.choices, default=Platform.ANDROID)
    village = models.ForeignKey(
        "places.Village", on_delete=models.CASCADE, related_name="push_devices"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return f"{self.get_platform_display()} phone in {self.village.name}"
