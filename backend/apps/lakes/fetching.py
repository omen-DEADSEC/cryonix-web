"""The daily job: look for new images, download them, map the lakes (LM-01, LM-02), then flag
lakes for review and rank them by danger (LM-06, LM-10).

Run by `manage.py fetch_satellite_images`. On AWS a Kubernetes CronJob starts it every hour
with `--if-due` (infra/k8s/overlays/production/fetch-images-cronjob.yaml), and it works as
often as the Settings page says: every 24 hours unless an administrator changes it. A failed
download never stops the job: the image is tried again on the next run, up to
IMAGE_MAX_ATTEMPTS times, and the system status page shows it.
"""

import logging
from datetime import timedelta

from django.conf import settings
from django.utils import timezone

from apps.places.models import Valley
from apps.system_settings.services import load_settings

from .flags import flag_lakes
from .hazard import rank_valley
from .mapping import images_to_map, map_image
from .models import FetchRun, SatelliteImage
from .source import SourceError, get_source

logger = logging.getLogger(__name__)
Status = SatelliteImage.Status
EARLY = timedelta(minutes=30)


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


def _reason(error, what):
    """The text for the status page. An error nobody planned for goes to the log in full; the
    page only names its kind, because the text may hold internal details."""
    if isinstance(error, SourceError):
        logger.warning("%s: %s", what, error)
        return str(error)
    logger.error("%s: unexpected error", what, exc_info=error)
    return f"Unexpected error ({type(error).__name__}). The details are in the server log."


def _download(image):
    """True when the image is here. A failure is saved on the image, not raised."""
    image.attempts += 1
    image.last_try_at = timezone.now()
    try:
        get_source().download(image)
        image.status, image.last_error = Status.DOWNLOADED, ""
    except Exception as error:  # one bad image must not stop the others
        gave_up = image.attempts >= settings.IMAGE_MAX_ATTEMPTS
        image.status = Status.FAILED if gave_up else Status.RETRY
        image.last_error = _reason(error, f"Download of {image.scene_id}")[:300]
    image.save(update_fields=["attempts", "last_try_at", "status", "last_error"])
    return image.status == Status.DOWNLOADED


def _search_all(run, now):
    for valley in Valley.objects.filter(is_pilot=True):
        try:
            run.new_images += _find_new_images(valley, now)
        except Exception as error:  # the other valleys are still searched
            reason = _reason(error, f"Search for {valley.name}")
            run.problems.append(f"{valley.name}: could not look for new images. {reason}")


def _download_all(run):
    waiting = SatelliteImage.objects.filter(status__in=[Status.WAITING, Status.RETRY])
    for image in waiting.select_related("valley").order_by("acquired_at"):
        if _download(image):
            run.downloaded += 1
        else:
            run.failed += 1


def _map_all(run):
    for image in images_to_map():
        try:
            map_image(image)
        except Exception as error:  # tried again on the next run
            reason = _reason(error, f"Mapping of {image.scene_id}")
            run.problems.append(f"{image.scene_id}: lakes not mapped yet. {reason}")


def _judge_all(run, now):
    """Flags and ranks from the newest results. A lake is flagged here, never raised."""
    try:
        flag_lakes(now)
        for valley in Valley.objects.filter(is_pilot=True):
            rank_valley(valley)
    except Exception as error:  # the images are saved; the next run judges them again
        run.problems.append(f"Lakes not checked for changes yet. {_reason(error, 'Flags')}")


def is_due(now=None):
    """Whether the time set in Settings, "Satellite check every (hours)", has passed since the
    last run that ended. The job starts every hour, so a few minutes early is on time."""
    now = now or timezone.now()
    last = FetchRun.objects.filter(finished_at__isnull=False).first()
    wait = timedelta(hours=load_settings().satellite_check_hours) - EARLY
    return last is None or now - last.started_at >= wait


def fetch_images(now=None):
    """One run of the job. Returns its FetchRun, which always gets an end."""
    now = now or timezone.now()
    run = FetchRun.objects.create(started_at=now, status=FetchRun.Status.RUNNING)
    try:
        _search_all(run, now)
        _download_all(run)
        _map_all(run)
        _judge_all(run, now)
    except Exception as error:
        run.problems.append(f"The run stopped early. {_reason(error, 'Satellite job')}")
        raise
    finally:
        problems = run.failed or run.problems
        run.status = FetchRun.Status.PROBLEMS if problems else FetchRun.Status.OK
        run.finished_at = timezone.now()
        run.save()
    return run
