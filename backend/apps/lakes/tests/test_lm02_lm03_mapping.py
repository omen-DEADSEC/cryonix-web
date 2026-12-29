"""LM-02 (FC-26): every glacial lake mapped at each pass.

Acceptance criteria:
- Each lake gets an outline and an area for every usable image.
- Each lake keeps the same ID over time.
- Water bodies below the minimum size are left out.

LM-03 (FC-27): the system uses radar when cloud hides the optical image.

Acceptance criteria:
- When cloud covers a lake, the Sentinel-1 result is used.
- The lake record shows which sensor was used.
"""

import pytest
from django.contrib.gis.geos import MultiPolygon, Polygon

from apps.lakes.fetching import fetch_images
from apps.lakes.mapping import images_to_map, map_image
from apps.lakes.models import Lake
from apps.lakes.services import lake_rows
from apps.lakes.source import Water
from apps.notifications.models import Notification

from .factories import add_image, at, cloud_over, water

pytestmark = pytest.mark.django_db


def newest(lake):
    return lake.measurements.first()


# ---------- LM-02: an outline and an area for every usable image ----------


def test_every_lake_gets_an_outline_and_an_area(fake_source, ghizer, badswat):
    fake_source.found = [water(73.582, 36.735)]

    map_image(add_image(ghizer, "S2", at(12, 20)))

    result = newest(badswat)
    assert result.image.scene_id == "TEST_S2_Ghizer_20261220"
    assert result.outline.valid
    assert result.area_ha == pytest.approx(5.7, abs=0.1)  # an oval: degrees shrink northwards


def test_sample_source_maps_every_lake_of_the_valley(ghizer):
    fetch_images(now=at(12, 18))

    rows = {row["code"]: row for row in lake_rows(valley=ghizer)}
    assert set(rows) == {"L-001", "L-002", "L-003"}
    assert all(row["last_pass"].day == 17 for row in rows.values())
    assert rows["L-001"]["area_ha"] == pytest.approx(18.4, rel=0.01)


def test_mapping_an_image_twice_keeps_one_result(fake_source, ghizer, badswat):
    fake_source.found = [water(73.582, 36.735)]
    image = add_image(ghizer, "S2", at(12, 20))

    map_image(image)
    map_image(image)

    assert badswat.measurements.filter(image=image).count() == 1


def test_mapping_never_changes_the_level_or_the_past_maximum(fake_source, ghizer, badswat):
    fake_source.found = [water(73.582, 36.735, radius_m=600)]

    map_image(add_image(ghizer, "S2", at(12, 20)))

    badswat.refresh_from_db()
    assert badswat.level == "watch"
    assert badswat.past_max_ha == pytest.approx(16.7)


# ---------- LM-02: the same ID over time ----------


def test_a_lake_that_grows_and_shifts_keeps_its_code(fake_source, ghizer, badswat):
    fake_source.found = [water(73.584, 36.736, radius_m=300)]

    map_image(add_image(ghizer, "S2", at(12, 20)))

    assert Lake.objects.filter(valley=ghizer).count() == 3
    assert newest(badswat).area_ha > 20


def test_two_parts_of_one_lake_are_one_result(fake_source, ghizer, badswat):
    fake_source.found = [water(73.5805, 36.735, 90), water(73.5835, 36.735, 90)]

    map_image(add_image(ghizer, "S2", at(12, 20)))

    assert len(newest(badswat).outline) == 2


def test_new_water_becomes_a_new_lake_with_the_next_code(fake_source, ghizer):
    fake_source.found = [water(73.4, 36.5)]
    map_image(add_image(ghizer, "S2", at(12, 20)))

    lake = Lake.objects.get(code="L-006")
    assert (lake.valley, lake.level, lake.hazard_rank) == (ghizer, "baseline", 4)

    map_image(add_image(ghizer, "S2", at(12, 25)))
    assert Lake.objects.count() == 6
    assert lake.measurements.count() == 2


def test_codes_go_on_after_l_999(fake_source, ghizer, badswat):
    Lake.objects.filter(code="L-002").update(code="L-999")
    Lake.objects.filter(code="L-003").update(code="L-1000")
    fake_source.found = [water(73.4, 36.5)]

    map_image(add_image(ghizer, "S2", at(12, 20)))

    assert Lake.objects.filter(code="L-1001").exists()


def test_the_first_lake_of_all_is_l_001(fake_source, ghizer):
    Lake.objects.all().delete()
    fake_source.found = [water(73.4, 36.5)]

    map_image(add_image(ghizer, "S2", at(12, 20)))

    assert Lake.objects.get().code == "L-001"


# ---------- LM-02: water below the minimum size ----------


def test_water_below_the_minimum_size_is_left_out(fake_source, ghizer, settings):
    settings.LAKE_MIN_AREA_HA = 1
    fake_source.found = [water(73.4, 36.5, radius_m=50)]  # about 0.6 ha

    map_image(add_image(ghizer, "S2", at(12, 20)))

    assert Lake.objects.count() == 5


# ---------- LM-03: radar when cloud covers the lake ----------


def test_cloudy_optical_image_gives_no_result(fake_source, ghizer, badswat):
    fake_source.found = [water(73.582, 36.735)]

    map_image(add_image(ghizer, "S2", at(12, 20), clouds=cloud_over(badswat)))

    assert newest(badswat).image.acquired_at == at(12, 12)  # the last result stays
    row = lake_rows(code="L-001")[0]
    assert row["is_under_cloud"] is True


@pytest.mark.parametrize("radar_first", [True, False])
def test_radar_is_used_for_a_lake_under_cloud(fake_source, ghizer, badswat, radar_first):
    fake_source.found = [water(73.582, 36.735)]
    if radar_first:  # an earlier clear image, so the radar image was not needed at first
        map_image(add_image(ghizer, "S2", at(12, 18)))
        assert newest(badswat).image.sensor == "S2"
    optical = add_image(ghizer, "S2", at(12, 22), clouds=cloud_over(badswat))
    radar = add_image(ghizer, "S1", at(12, 21, 18))

    for image in [radar, optical] if radar_first else [optical, radar]:
        map_image(image)

    row = lake_rows(code="L-001")[0]
    assert newest(badswat).image == radar
    assert row["sensor"] == "S1"
    assert row["sensor_name"] == "Sentinel-1"
    assert row["is_under_cloud"] is False


def test_radar_from_two_days_before_is_not_called_cloudy(fake_source, ghizer, badswat):
    fake_source.found = [water(73.582, 36.735)]
    map_image(add_image(ghizer, "S1", at(12, 20, 18)))
    map_image(add_image(ghizer, "S2", at(12, 22), clouds=cloud_over(badswat)))

    row = lake_rows(code="L-001")[0]

    assert (row["sensor"], row["is_under_cloud"]) == ("S1", False)


def test_an_old_radar_result_is_marked_when_cloud_stays(fake_source, ghizer, badswat):
    fake_source.found = [water(73.582, 36.735)]
    map_image(add_image(ghizer, "S1", at(12, 16, 18)))
    map_image(add_image(ghizer, "S2", at(12, 22), clouds=cloud_over(badswat)))

    assert lake_rows(code="L-001")[0]["is_under_cloud"] is True


def test_late_radar_is_used_although_an_earlier_optical_image_was_clear(
    fake_source, ghizer, badswat
):
    fake_source.found = [water(73.582, 36.735)]
    map_image(add_image(ghizer, "S2", at(12, 20)))
    map_image(add_image(ghizer, "S2", at(12, 22), clouds=cloud_over(badswat)))

    map_image(add_image(ghizer, "S1", at(12, 21, 18)))

    assert newest(badswat).image.sensor == "S1"


def test_only_the_lakes_under_cloud_use_radar(fake_source, ghizer, badswat):
    immit = Lake.objects.get(code="L-002")
    fake_source.found = [water(73.582, 36.735), water(73.705, 36.752)]

    map_image(add_image(ghizer, "S2", at(12, 22), clouds=cloud_over(badswat)))
    map_image(add_image(ghizer, "S1", at(12, 21, 18)))

    sensors = {row["code"]: row["sensor"] for row in lake_rows(valley=ghizer)}
    assert (sensors["L-001"], sensors["L-002"]) == ("S1", "S2")
    assert newest(immit).image.acquired_at == at(12, 22)


def test_a_clear_optical_image_is_preferred_to_radar(fake_source, ghizer, badswat):
    fake_source.found = [water(73.582, 36.735)]
    map_image(add_image(ghizer, "S2", at(12, 20)))

    map_image(add_image(ghizer, "S1", at(12, 21, 18)))

    assert newest(badswat).image.sensor == "S2"


def test_radar_is_used_when_there_is_no_optical_image(fake_source, ghizer, badswat):
    fake_source.found = [water(73.582, 36.735)]

    map_image(add_image(ghizer, "S1", at(12, 21, 18)))

    assert newest(badswat).image.sensor == "S1"


def test_water_under_cloud_is_not_taken_as_a_new_lake(fake_source, ghizer, badswat):
    fake_source.found = [water(73.595, 36.745)]

    map_image(add_image(ghizer, "S2", at(12, 20), clouds=cloud_over(badswat)))

    assert Lake.objects.count() == 5


def test_mapping_reads_only_the_newest_outlines(
    fake_source, ghizer, badswat, django_assert_max_num_queries
):
    fake_source.found = [water(73.582, 36.735)]
    image = add_image(ghizer, "S2", at(12, 20))

    with django_assert_max_num_queries(10):
        map_image(image)


def test_optical_images_are_mapped_before_radar(ghizer):
    radar = add_image(ghizer, "S1", at(12, 20, 18))
    optical = add_image(ghizer, "S2", at(12, 22))

    assert images_to_map() == [optical, radar]


def test_sample_story_failed_radar_download_then_used(ghizer):
    """The sample source on 25 December: the radar image fails first, then replaces cloud."""
    fetch_images(now=at(12, 25))
    row = lake_rows(code="L-001")[0]
    assert (row["last_pass"].day, row["is_under_cloud"]) == (17, True)

    fetch_images(now=at(12, 25, 12))
    row = lake_rows(code="L-001")[0]
    assert (row["last_pass"].day, row["sensor"]) == (21, "S1")


# ---------- a lake that becomes small or disappears ----------


def test_a_lake_that_disappears_gets_area_zero(fake_source, ghizer, badswat, tildas):
    fake_source.found = [water(73.582, 36.735)]

    map_image(add_image(ghizer, "S2", at(12, 20)))

    assert newest(tildas).area_ha == 0
    assert newest(tildas).outline.empty
    row = lake_rows(code="L-003")[0]
    assert (row["area_ha"], row["area_change_percent"], row["is_under_cloud"]) == (0, -100, False)


def test_a_known_lake_below_the_minimum_size_keeps_its_result(fake_source, ghizer, badswat):
    fake_source.found = [water(73.582, 36.735, radius_m=40)]  # about 0.4 ha

    map_image(add_image(ghizer, "S2", at(12, 20)))

    assert newest(badswat).area_ha == pytest.approx(0.4, abs=0.05)


def test_a_lake_that_comes_back_keeps_its_code(fake_source, ghizer, badswat):
    map_image(add_image(ghizer, "S2", at(12, 20)))
    fake_source.found = [water(73.582, 36.735)]

    map_image(add_image(ghizer, "S2", at(12, 25)))

    assert Lake.objects.count() == 5
    assert newest(badswat).area_ha > 5


def test_an_image_from_before_the_lake_was_known_says_nothing(fake_source, ghizer):
    fake_source.found = [water(73.4, 36.5)]
    map_image(add_image(ghizer, "S2", at(12, 20)))
    fake_source.found = []

    map_image(add_image(ghizer, "S2", at(12, 15)))

    assert Lake.objects.get(code="L-006").measurements.count() == 1


def test_a_lake_without_an_outline_under_cloud_uses_radar(fake_source, ghizer, badswat):
    """The model often finds no water at all below a cloud."""
    fake_source.found = [water(73.582, 36.735)]
    radar = add_image(ghizer, "S1", at(12, 21, 18))
    map_image(add_image(ghizer, "S2", at(12, 20)))
    map_image(radar)
    fake_source.outlines = lambda image: [Water(water(73.582, 36.735))] if image == radar else []

    map_image(add_image(ghizer, "S2", at(12, 22), clouds=cloud_over(badswat)))

    assert (newest(badswat).image, newest(badswat).area_ha > 5) == (radar, True)


def test_the_visible_half_of_a_cloudy_lake_is_not_its_area(fake_source, ghizer, badswat):
    west = badswat.location.x - 0.02
    south, north = badswat.location.y - 0.02, badswat.location.y + 0.02
    cloud = Polygon.from_bbox((west, south, badswat.location.x, north))
    fake_source.found = [water(73.5835, 36.735, radius_m=40)]  # beside the cloud

    map_image(add_image(ghizer, "S2", at(12, 20), clouds=MultiPolygon(cloud, srid=4326)))

    assert newest(badswat).image.acquired_at == at(12, 12)  # the last result stays


# ---------- the officers hear about a new lake ----------


def test_the_officers_are_told_about_a_new_lake(fake_source, ghizer, officer, staff_user):
    fake_source.found = [water(73.4, 36.5)]
    map_image(add_image(ghizer, "S2", at(12, 20)))

    notice = Notification.objects.get()
    assert notice.recipient == officer
    assert (notice.title, notice.link) == ("New lake found: L-006", "/lakes/L-006")

    map_image(add_image(ghizer, "S2", at(12, 25)))
    assert Notification.objects.count() == 1


def test_many_new_lakes_of_one_image_are_one_notice(fake_source, ghizer, officer):
    fake_source.found = [water(73.4 + step / 50, 36.4) for step in range(3)]

    map_image(add_image(ghizer, "S2", at(12, 20)))

    notice = Notification.objects.get()
    assert (notice.title, notice.link) == ("3 new lakes found", "/lakes")
    assert "L-006, L-007, L-008" in notice.body
