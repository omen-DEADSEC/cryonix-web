"""The daily job: look for new images, download them, map the lakes (LM-01, LM-02).

Run by `manage.py fetch_satellite_images`; on AWS a Kubernetes CronJob starts it every
morning (infra/k8s/overlays/production/fetch-images-cronjob.yaml). A failed download never
stops the job: the image is tried again on the next run, up to IMAGE_MAX_ATTEMPTS times, and
the system status page shows it.
"""

import logging
from datetime import timedelta

from django.conf import settings
from django.utils import timezone

from apps.places.models import Valley

from .mapping import images_to_map, map_image
from .models import FetchRun, SatelliteImage
from .source import SourceError, get_source

logger = logging.getLogger(__name__)
Status = SatelliteImage.Status


def _search_from(valley, now):
    """A week before the newest known image, because some images are published late."""
    newest = valley.images.order_by("-acquired_at").first()
    start = newest.acquired_at if newest else now
    return start - timedelta(days=settings.IMAGE_SEARCH_OVERLAP_DAYS)


def _find_new_images(valley, now):
    added = 0
    for scene in get_source().search(valley, _search_from(valley, now), now):
        _, created = SatelliteImage.objects.get_or_create(
            scene_id=scene.scene_id,
            defaults={
                "valley": valley,
                "sensor": scene.sensor,
                "acquired_at": scene.acquired_at,
                "cloud_percent": scene.cloud_percent,
                "clouds": scene.clouds,
                "is_sample": scene.is_sample,
            },
        )
        added += created
    return added


def _download(image):
    """True when the image is here. A failure is saved on the image, not raised."""
    image.attempts += 1
    image.last_try_at = timezone.now()
    try:
        get_source().download(image)
        image.status, image.last_error = Status.DOWNLOADED, ""
    except SourceError as error:
        gave_up = image.attempts >= settings.IMAGE_MAX_ATTEMPTS
        image.status = Status.FAILED if gave_up else Status.RETRY
        image.last_error = str(error)[:300]
        logger.warning("Download of %s failed: %s", image.scene_id, error)
    image.save(update_fields=["attempts", "last_try_at", "status", "last_error"])
    return image.status == Status.DOWNLOADED


def fetch_images(now=None):
    """One run of the daily job. Returns its FetchRun."""
    now = now or timezone.now()
    run = FetchRun.objects.create(started_at=now)

    for valley in Valley.objects.filter(is_pilot=True):
        try:
            run.new_images += _find_new_images(valley, now)
        except SourceError as error:
            run.problems.append(f"{valley.name}: could not look for new images. {error}")

    waiting = SatelliteImage.objects.filter(status__in=[Status.WAITING, Status.RETRY])
    for image in waiting.select_related("valley").order_by("acquired_at"):
        if _download(image):
            run.downloaded += 1
        else:
            run.failed += 1

    for image in images_to_map():
        try:
            map_image(image)
        except SourceError as error:
            run.problems.append(f"{image.scene_id}: lakes not mapped yet. {error}")

    run.status = FetchRun.Status.PROBLEMS if run.failed or run.problems else FetchRun.Status.OK
    run.finished_at = timezone.now()
    run.save()
    return run
