"""Satellite images, glacial lakes and the area of every lake at each pass (LM-01 to LM-05).

SatelliteImage   one Sentinel-1 or Sentinel-2 image of a valley, and how its download went
FetchRun         one run of the daily job, for the system status page
Lake             a lake with a code that never changes (L-001, L-002, ...)
LakeMeasurement  the outline and area of one lake in one image
LakeNote         what is known about the glacier, the slope and the dam around a lake
"""

from django.contrib.gis.db import models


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
    # Largest area on record. It moves only when a flag is reviewed (LM-06, LM-07).
    past_max_ha = models.FloatField()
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

    class Meta:
        ordering = ["id"]
        constraints = [
            models.UniqueConstraint(fields=["lake", "subject"], name="one_note_per_subject"),
        ]

    def __str__(self):
        return f"{self.lake.code} {self.subject}: {self.state}"
