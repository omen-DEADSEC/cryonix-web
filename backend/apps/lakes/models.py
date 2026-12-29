"""Satellite images, glacial lakes, and how the danger of a lake is judged (LM-01 to LM-11).

SatelliteImage   one Sentinel-1 or Sentinel-2 image of a valley, and how its download went
FetchRun         one run of the daily job, for the system status page
Lake             a lake with a code that never changes (L-001, L-002, ...)
LakeMeasurement  the outline and area of one lake in one image
LakeNote         what is known about the glacier, the slope and the dam around a lake
LakeFlag         a change that an officer confirms or rejects (LM-06, LM-07)
WeatherCheck     the forecast at one lake on one day (LM-08)
LakeClimate      normal temperatures at one lake, to tell a heat wave from a warm day (LM-08)
"""

from django.conf import settings
from django.contrib.gis.db import models
from django.db.models import Q


class SatelliteImage(models.Model):
    class Sensor(models.TextChoices):
        OPTICAL = "S2", "Sentinel-2"
        RADAR = "S1", "Sentinel-1"

    class Status(models.TextChoices):
        WAITING = "waiting", "Waiting for download"
        DOWNLOADED = "downloaded", "Downloaded"
        RETRY = "retry", "Will be tried again"
        FAILED = "failed", "Failed"

    valley = models.ForeignKey("places.Valley", on_delete=models.PROTECT, related_name="images")
    scene_id = models.CharField(max_length=120, unique=True)
    sensor = models.CharField(max_length=2, choices=Sensor.choices)
    acquired_at = models.DateTimeField()
    # Radar sees through cloud, so Sentinel-1 images have no cloud cover
    cloud_percent = models.PositiveSmallIntegerField(null=True, blank=True)
    clouds = models.MultiPolygonField(null=True, blank=True)

    status = models.CharField(max_length=10, choices=Status.choices, default=Status.WAITING)
    attempts = models.PositiveSmallIntegerField(default=0)
    last_error = models.CharField(max_length=300, blank=True)
    last_try_at = models.DateTimeField(null=True, blank=True)
    mapped_at = models.DateTimeField(null=True, blank=True, help_text="When its lakes were mapped")
    is_sample = models.BooleanField(default=False)

    class Meta:
        ordering = ["-acquired_at", "scene_id"]
        indexes = [models.Index(fields=["valley", "sensor", "-acquired_at"])]

    def __str__(self):
        return self.scene_id


class FetchRun(models.Model):
    class Status(models.TextChoices):
        RUNNING = "running", "Running"
        OK = "ok", "Finished"
        PROBLEMS = "problems", "Finished with problems"

    started_at = models.DateTimeField()
    finished_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.RUNNING)
    new_images = models.PositiveIntegerField(default=0)
    downloaded = models.PositiveIntegerField(default=0)
    failed = models.PositiveIntegerField(default=0)
    problems = models.JSONField(default=list, blank=True)

    class Meta:
        ordering = ["-started_at"]

    def __str__(self):
        return f"{self.started_at:%Y-%m-%d %H:%M} {self.status}"


class Lake(models.Model):
    class Level(models.TextChoices):
        BASELINE = "baseline", "Baseline"
        ADVISORY = "advisory", "Advisory"
        WATCH = "watch", "Watch"
        WARNING = "warning", "Warning"

    code = models.CharField(max_length=10, unique=True)
    name = models.CharField(max_length=100)
    valley = models.ForeignKey("places.Valley", on_delete=models.PROTECT, related_name="lakes")
    location = models.PointField()
    dam_type = models.CharField(max_length=50, default="Not known yet")
    elevation_m = models.PositiveIntegerField(null=True, blank=True)
    first_village = models.CharField(max_length=100, blank=True)
    village_distance_km = models.FloatField(null=True, blank=True)
    level = models.CharField(max_length=10, choices=Level.choices, default=Level.BASELINE)
    # Largest area on record before the present growth; the limits in Settings refer to it
    past_max_ha = models.FloatField()
    # People in the reach of a flood. From the Exposure epic later; empty = not known yet.
    people_downstream = models.PositiveIntegerField(null=True, blank=True)
    # Worked out by hazard.py after every run of the daily job (LM-10)
    hazard_score = models.PositiveSmallIntegerField(default=0, help_text="0 to 100")
    hazard_rank = models.PositiveIntegerField(help_text="Rank in its valley, 1 = most dangerous")
    is_sample = models.BooleanField(default=False)

    class Meta:
        ordering = ["code"]

    def __str__(self):
        return f"{self.code} {self.name}"


class LakeMeasurement(models.Model):
    lake = models.ForeignKey(Lake, on_delete=models.CASCADE, related_name="measurements")
    image = models.ForeignKey(SatelliteImage, on_delete=models.PROTECT, related_name="measurements")
    outline = models.MultiPolygonField()
    area_ha = models.FloatField()
    # LM-09: how far the models agree, and the parts that only some of them call water.
    # Empty when a single model made the outline.
    agreement_percent = models.PositiveSmallIntegerField(null=True, blank=True)
    uncertain = models.MultiPolygonField(null=True, blank=True)

    class Meta:
        ordering = ["-image__acquired_at"]
        constraints = [
            models.UniqueConstraint(fields=["lake", "image"], name="one_measurement_per_image"),
        ]

    def __str__(self):
        return f"{self.lake.code} {self.area_ha} ha"


class LakeNote(models.Model):
    class Subject(models.TextChoices):
        GLACIER = "glacier", "Glacier behind lake"
        SLOPE = "slope", "Slope above lake"
        DAM = "dam", "Dam"

    class State(models.TextChoices):
        NORMAL = "normal", "Normal"
        STABLE = "stable", "Stable"
        MOVING = "moving", "Moving"
        CHANGED = "changed", "Changed"

    lake = models.ForeignKey(Lake, on_delete=models.CASCADE, related_name="notes")
    subject = models.CharField(max_length=10, choices=Subject.choices)
    state = models.CharField(max_length=10, choices=State.choices)
    text = models.CharField(max_length=200)
    # The two dates that were compared to find this state (LM-06)
    compared_from = models.DateField(null=True, blank=True)
    compared_to = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["id"]
        constraints = [
            models.UniqueConstraint(fields=["lake", "subject"], name="one_note_per_subject"),
        ]

    def __str__(self):
        return f"{self.lake.code} {self.subject}: {self.state}"


class LakeFlag(models.Model):
    class Reason(models.TextChoices):
        AREA = "area", "Area above past maximum"
        SURROUNDINGS = "surroundings", "Surroundings changed"
        CLEARED = "cleared", "Back below the limit"
        DROP = "drop", "Sudden loss of water"

    class Status(models.TextChoices):
        OPEN = "open", "Waiting for review"
        CONFIRMED = "confirmed", "Confirmed"
        REJECTED = "rejected", "Rejected"
        WITHDRAWN = "withdrawn", "No longer seen"

    lake = models.ForeignKey(Lake, on_delete=models.CASCADE, related_name="flags")
    # The main reason decides the suggested level. `reasons` has every reason of the flag with
    # the day it was seen last: {"area": "2026-12-22", "surroundings": "2026-12-20"}
    reason = models.CharField(max_length=15, choices=Reason.choices)
    reasons = models.JSONField(default=dict, blank=True)
    text = models.CharField(max_length=300)
    # The two dates that were compared, and the areas when the area is the reason
    compared_from = models.DateField()
    compared_to = models.DateField()
    area_from_ha = models.FloatField(null=True, blank=True)
    area_to_ha = models.FloatField(null=True, blank=True)
    suggested_level = models.CharField(max_length=10, choices=Lake.Level.choices)
    opened_at = models.DateTimeField()

    status = models.CharField(max_length=10, choices=Status.choices, default=Status.OPEN)
    decided_at = models.DateTimeField(null=True, blank=True)
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    # Copied, so the decision stays readable when the account is removed
    decided_by_name = models.CharField(max_length=150, blank=True)
    note = models.CharField(max_length=500, blank=True)
    is_sample = models.BooleanField(default=False)

    class Meta:
        ordering = ["-opened_at", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["lake"], condition=Q(status="open"), name="one_open_flag_per_lake"
            ),
        ]

    @property
    def reason_names(self):
        """Every reason in words, the main one first."""
        others = [name for name in self.reasons if name != self.reason]
        return " · ".join(self.Reason(name).label for name in [self.reason, *others])

    def __str__(self):
        return f"{self.lake.code} {self.reason_names} ({self.status})"


class WeatherCheck(models.Model):
    lake = models.ForeignKey(Lake, on_delete=models.CASCADE, related_name="weather_checks")
    day = models.DateField()
    checked_at = models.DateTimeField()
    # [{"date", "max_temp_c", "normal_max_c", "freezing_level_m", "rain_mm"}, ...]
    days = models.JSONField(default=list, blank=True)
    is_dangerous = models.BooleanField(default=False)
    text = models.CharField(max_length=300, blank=True)
    source = models.CharField(max_length=100, blank=True)
    error = models.CharField(max_length=300, blank=True, help_text="Why there is no forecast")
    is_sample = models.BooleanField(default=False)

    class Meta:
        ordering = ["-day"]
        constraints = [
            models.UniqueConstraint(fields=["lake", "day"], name="one_weather_check_per_day"),
        ]

    def __str__(self):
        return f"{self.lake.code} {self.day}"


class LakeClimate(models.Model):
    lake = models.OneToOneField(Lake, on_delete=models.CASCADE, related_name="climate")
    first_year = models.PositiveSmallIntegerField()
    last_year = models.PositiveSmallIntegerField()
    # Normal highest temperature of each day of the year: {"01-31": -4.2, ...}
    normal_max_c = models.JSONField()

    def __str__(self):
        return f"{self.lake.code} {self.first_year} to {self.last_year}"
