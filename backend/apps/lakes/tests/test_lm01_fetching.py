"""LM-01 (FC-25): fetch new Sentinel-1 and Sentinel-2 images automatically.

Acceptance criteria:
- A scheduled job looks for new images every day.
- New images are saved with date, sensor and cloud cover.
- A failed download is tried again and shown on the system status page.
"""

import re
from datetime import timedelta
from pathlib import Path

import pytest
from django.core.management import call_command
from django.urls import reverse
from django.utils import timezone

from apps.lakes.fetching import fetch_images, is_due
from apps.lakes.models import FetchRun, SatelliteImage
from apps.lakes.source import SourceError
from apps.organisations.models import Organisation
from apps.system_settings.services import load_settings

from .factories import at

pytestmark = pytest.mark.django_db

IMAGES_URL = reverse("monitoring:images")
CRONJOB = Path("infra/k8s/overlays/production/fetch-images-cronjob.yaml")


# ---------- a scheduled job looks for new images every day ----------


def test_the_production_cronjob_starts_the_command():
    repository = Path(__file__).resolve().parents[4]
    if not (repository / CRONJOB).exists():
        pytest.skip("Only the backend folder is here (inside its container)")
    manifest = (repository / CRONJOB).read_text()

    assert '"fetch_satellite_images", "--if-due"' in manifest
    assert re.search(r'schedule: "\d+ \* \* \* \*"', manifest)  # every hour, see is_due


def test_the_job_works_once_a_day(fake_source, capsys):
    call_command("fetch_satellite_images", "--if-due")
    call_command("fetch_satellite_images", "--if-due")

    assert "Not due yet." in capsys.readouterr().out
    assert FetchRun.objects.count() == 1
    start = FetchRun.objects.get().started_at
    assert is_due(start + timedelta(hours=23)) is False
    assert is_due(start + timedelta(hours=23, minutes=45)) is True


def test_the_job_follows_the_time_in_the_settings(fake_source):
    settings_row = load_settings()
    settings_row.satellite_check_hours = 6
    settings_row.save()
    start = fetch_images().started_at

    assert is_due(start + timedelta(hours=5)) is False
    assert is_due(start + timedelta(hours=6)) is True


def test_a_run_that_never_ended_does_not_count(db):
    FetchRun.objects.create(started_at=timezone.now())

    assert is_due() is True


def test_the_command_fetches_images_and_reports_the_result(fake_source, capsys):
    call_command("fetch_satellite_images")

    assert "Finished: 2 new image(s), 2 downloaded, 0 failed." in capsys.readouterr().out
    assert FetchRun.objects.get().status == FetchRun.Status.OK


def test_the_command_prints_problems(fake_source, capsys):
    fake_source.search_error = SourceError("No answer.")

    call_command("fetch_satellite_images")

    assert "Ghizer: could not look for new images. No answer." in capsys.readouterr().out


# ---------- new images are saved with date, sensor and cloud cover ----------


def test_new_image_is_saved_with_date_sensor_and_cloud_cover(fake_source):
    fetch_images(now=at(12, 20))

    image = SatelliteImage.objects.get(scene_id="TEST_Ghizer")
    assert image.acquired_at == at(12, 20)
    assert image.sensor == "S2"
    assert image.cloud_percent == 12
    assert image.status == SatelliteImage.Status.DOWNLOADED


def test_the_same_image_is_saved_only_once(fake_source):
    fetch_images(now=at(12, 20))
    second = fetch_images(now=at(12, 21))

    assert second.new_images == 0
    assert SatelliteImage.objects.filter(scene_id="TEST_Ghizer").count() == 1


def test_only_pilot_valleys_are_searched(fake_source, ghizer):
    ghizer.is_pilot = False
    ghizer.save()

    fetch_images(now=at(12, 20))

    assert not SatelliteImage.objects.filter(scene_id="TEST_Ghizer").exists()


def test_sample_source_brings_both_sensors():
    run = fetch_images(now=at(12, 18, 23))

    new = SatelliteImage.objects.filter(acquired_at__gt=at(12, 14))
    assert run.new_images == new.count() == 4
    assert {image.sensor for image in new} == {"S1", "S2"}


# ---------- a failed download is tried again ----------


def test_failed_download_is_tried_again_on_the_next_run(fake_source):
    fake_source.download_error = SourceError("The server did not answer.")
    first = fetch_images(now=at(12, 20))
    image = SatelliteImage.objects.get(scene_id="TEST_Ghizer")

    assert (first.status, first.failed) == (FetchRun.Status.PROBLEMS, 2)
    assert (image.status, image.attempts) == (SatelliteImage.Status.RETRY, 1)
    assert image.last_error == "The server did not answer."

    fake_source.download_error = None
    fetch_images(now=at(12, 21))
    image.refresh_from_db()

    assert (image.status, image.attempts) == (SatelliteImage.Status.DOWNLOADED, 2)
    assert image.last_error == ""


def test_download_is_given_up_after_the_last_attempt(fake_source, settings):
    settings.IMAGE_MAX_ATTEMPTS = 2
    fake_source.download_error = SourceError("The server did not answer.")

    for day in (20, 21, 22):
        fetch_images(now=at(12, day))

    image = SatelliteImage.objects.get(scene_id="TEST_Ghizer")
    assert (image.status, image.attempts) == (SatelliteImage.Status.FAILED, 2)


def test_mapping_is_tried_again_when_the_model_does_not_answer(fake_source, monkeypatch):
    def no_answer(image):
        raise SourceError("The model did not answer.")

    monkeypatch.setattr(fake_source, "outlines", no_answer)
    run = fetch_images(now=at(12, 20))

    image = SatelliteImage.objects.get(scene_id="TEST_Ghizer")
    assert image.mapped_at is None
    assert "TEST_Ghizer: lakes not mapped yet. The model did not answer." in run.problems

    monkeypatch.undo()
    monkeypatch.setattr("apps.lakes.mapping.get_source", lambda: fake_source)
    monkeypatch.setattr("apps.lakes.fetching.get_source", lambda: fake_source)
    fetch_images(now=at(12, 21))
    image.refresh_from_db()
    assert image.mapped_at is not None


# ---------- an error that nobody planned for ----------


def test_one_unexpected_error_does_not_stop_the_other_images(fake_source, monkeypatch):
    def broken(image):
        if image.valley.name == "Ghizer":
            raise TimeoutError("connection to 10.0.0.5 timed out")

    monkeypatch.setattr(fake_source, "download", broken)

    run = fetch_images(now=at(12, 20))

    assert (run.status, run.downloaded, run.failed) == (FetchRun.Status.PROBLEMS, 1, 1)
    image = SatelliteImage.objects.get(scene_id="TEST_Ghizer")
    assert image.status == SatelliteImage.Status.RETRY
    assert image.last_error.startswith("Unexpected error (TimeoutError)")
    assert "10.0.0.5" not in image.last_error  # internal details stay in the log


def test_a_run_that_stops_early_gets_an_end_and_a_reason(fake_source, monkeypatch):
    def broken(run):
        raise MemoryError

    monkeypatch.setattr("apps.lakes.fetching._map_all", broken)

    with pytest.raises(MemoryError):
        fetch_images(now=at(12, 20))

    run = FetchRun.objects.get()
    assert run.status == FetchRun.Status.PROBLEMS
    assert run.finished_at is not None
    assert run.problems[0].startswith("The run stopped early.")


def test_status_page_shows_a_run_that_was_killed(client_for, officer):
    FetchRun.objects.create(started_at=timezone.now() - timedelta(hours=2))

    run = client_for(officer).get(IMAGES_URL).json()["last_run"]

    assert (run["status"], run["status_name"]) == ("problems", "Stopped before the end")


# ---------- and shown on the system status page ----------


def test_status_page_shows_the_failed_download(client_for, officer, fake_source):
    fake_source.download_error = SourceError("The server did not answer.")
    fetch_images()

    body = client_for(officer).get(IMAGES_URL).json()

    failed = {row["scene_id"]: row for row in body["failed_downloads"]}
    assert set(failed) == {"TEST_Ghizer", "TEST_Chitral"}
    assert failed["TEST_Ghizer"]["status_name"] == "Will be tried again"
    assert failed["TEST_Ghizer"]["last_error"] == "The server did not answer."
    assert body["last_run"]["status"] == "problems"
    assert body["is_overdue"] is False


def test_status_page_lists_new_images_with_date_sensor_and_cloud(client_for, officer):
    newest = client_for(officer).get(IMAGES_URL).json()["recent_images"][0]

    assert newest["valley"] == "Chitral"
    assert newest["sensor_name"] == "Sentinel-2"
    assert newest["cloud_percent"] == 38
    assert newest["acquired_at"].startswith("2026-12-13T05:40")


def test_status_page_warns_when_the_job_did_not_run(client_for, officer):
    client = client_for(officer)
    assert client.get(IMAGES_URL).json()["is_overdue"] is True

    FetchRun.objects.create(started_at=timezone.now() - timedelta(days=2))
    assert client.get(IMAGES_URL).json()["is_overdue"] is True


def test_staff_see_only_images_of_their_valleys(client_for, staff_user, chitral):
    organisation = Organisation.objects.create(name="Chitral only")
    organisation.valleys.set([chitral])
    staff_user.organisation = organisation
    staff_user.save()

    rows = client_for(staff_user).get(IMAGES_URL).json()["recent_images"]

    assert {row["valley"] for row in rows} == {"Chitral"}


def test_status_of_images_needs_a_dashboard_account(api_client, client_for, community_user):
    assert api_client.get(IMAGES_URL).status_code in (401, 403)
    assert client_for(community_user).get(IMAGES_URL).status_code == 403
