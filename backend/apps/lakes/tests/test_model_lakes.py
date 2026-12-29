"""Real lakes of the trained model beside the sample lakes (LM-02, LM-04, LM-09)."""

import pytest
from django.core.management import call_command

from apps.community.lakes import village_lakes
from apps.lakes.fetching import fetch_images
from apps.lakes.model_lakes import add_model_lakes, remove_model_lakes
from apps.lakes.models import Lake, LakeFlag, LakeMeasurement, SatelliteImage
from apps.lakes.services import lake_details, lake_rows
from apps.lakes.source import MODEL_SCENES
from apps.notifications.models import Notification
from apps.places.models import Village

from .factories import at

REAL = {"is_sample": False}


@pytest.fixture
def model_lakes(db):
    return add_model_lakes()


def test_adds_the_lakes_of_both_districts_after_the_sample_lakes(model_lakes):
    assert model_lakes == {"Ghizer": 135, "Chitral": 50}
    assert Lake.objects.filter(is_sample=True).count() == 5
    codes = {int(code[2:]) for code in Lake.objects.values_list("code", flat=True)}
    assert codes == set(range(1, 191))


def test_every_lake_has_an_outline_an_area_and_the_agreement(model_lakes):
    results = LakeMeasurement.objects.filter(lake__is_sample=False)
    assert results.count() == 185
    assert all(result.area_ha >= 0.95 and result.outline.valid for result in results)
    assert all(0 <= result.agreement_percent <= 100 for result in results)
    assert results.filter(uncertain__isnull=False).exists()


def test_names_the_lakes_that_the_picture_border_cuts(model_lakes):
    assert Lake.objects.filter(name="Unnamed lake (only part seen)").count() == 46
    assert Lake.objects.filter(name="Unnamed lake").count() == 139


def test_ranks_every_lake_of_a_valley_once(model_lakes):
    ranks = Lake.objects.filter(valley__name="Chitral").values_list("hazard_rank", flat=True)
    assert sorted(ranks) == list(range(1, 53))


def test_a_second_run_changes_nothing(model_lakes, capsys):
    call_command("import_model_lakes")
    assert "Nothing changed" in capsys.readouterr().out
    assert Lake.objects.filter(**REAL).count() == 185


def test_the_command_names_the_valleys_and_can_undo_it(db, capsys):
    before = {row["code"]: row["hazard_rank"] for row in lake_rows()}
    call_command("import_model_lakes")
    assert "Ghizer: 135 lakes added." in capsys.readouterr().out
    call_command("import_model_lakes", "--remove")
    assert "185 lakes removed." in capsys.readouterr().out
    assert not SatelliteImage.objects.filter(scene_id__startswith=MODEL_SCENES).exists()
    assert {row["code"]: row["hazard_rank"] for row in lake_rows()} == before


def test_undo_keeps_a_lake_that_was_seen_again(model_lakes):
    lake = Lake.objects.filter(**REAL).first()
    first = lake.measurements.get()
    later = SatelliteImage.objects.create(
        valley=lake.valley, scene_id="REAL_1", sensor="S2", acquired_at=at(12, 20)
    )
    LakeMeasurement.objects.create(
        lake=lake, image=later, outline=first.outline, area_ha=first.area_ha
    )
    assert remove_model_lakes() == 184
    assert lake.measurements.get().image == later


def test_the_page_says_when_the_lake_was_seen_and_not_that_cloud_hid_it(model_lakes):
    rows = lake_rows(**REAL)
    assert {row["last_pass"].year for row in rows} == {2020}
    assert not any(row["is_under_cloud"] for row in rows)
    assert all(row["growth_30_days_percent"] is None for row in rows)
    details = lake_details(rows[0]["code"])
    assert len(details["history"]) == len(details["images"]) == 1


def test_the_daily_job_with_sample_images_leaves_real_lakes_alone(model_lakes):
    run = fetch_images(at(12, 29))
    assert run.problems == []
    assert LakeMeasurement.objects.filter(lake__is_sample=False).count() == 185
    assert not LakeFlag.objects.filter(lake__is_sample=False).exists()
    assert Lake.objects.filter(is_sample=False).count() == 185


def test_nobody_is_notified(model_lakes):
    assert not Notification.objects.exists()


def test_villages_do_not_read_normal_from_an_old_picture(model_lakes):
    village = Village.objects.filter(valley__name="Ghizer").first()
    assert not any(row["name"].startswith("Unnamed lake") for row in village_lakes(village))
