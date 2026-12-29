"""LM-06 (FC-30): a lake is flagged when its area passes its past maximum or its surroundings
change, so it can be raised to Advisory.

Acceptance criteria:
- The flag gives the reason and the two dates compared.
- Flagged lakes go to the review queue.
- The level does not change until an officer confirms.
"""

from datetime import date, timedelta

import pytest
from django.db import IntegrityError, transaction

from apps.lakes.fetching import fetch_images
from apps.lakes.flags import flag_lakes
from apps.lakes.models import FetchRun, Lake, LakeFlag
from apps.lakes.reviews import decide
from apps.notifications.models import Notification

from .factories import at, change_settings, measure, water

pytestmark = pytest.mark.django_db


def open_flags():
    return LakeFlag.objects.filter(status="open")


def set_note(lake, subject, state, compared_to, text="Slow movement detected"):
    lake.notes.filter(subject=subject).update(
        state=state,
        text=text,
        compared_from=compared_to - timedelta(days=30),
        compared_to=compared_to,
    )


def test_the_sample_lakes_need_no_new_review():
    assert flag_lakes() == []


# ---------- the reason and the two dates ----------


def test_a_lake_above_its_past_maximum_is_flagged(tildas):
    measure(tildas, at(12, 20), 4.9)

    (flag,) = flag_lakes()

    assert flag.lake == tildas
    assert flag.reason == "area"
    assert flag.text == "Area +6.5% against its past maximum, over the limit of 5%."
    assert flag.compared_from == date(2026, 7, 15)  # the day of the past maximum
    assert flag.compared_to == date(2026, 12, 20)
    assert (flag.area_from_ha, flag.area_to_ha) == pytest.approx((4.6, 4.9))
    assert flag.suggested_level == "advisory"


def test_the_limit_comes_from_the_settings_page(tildas):
    measure(tildas, at(12, 20), 4.9)
    change_settings(advisory_growth_percent=8)

    assert flag_lakes() == []


@pytest.mark.parametrize(("subject", "state"), [("slope", "moving"), ("dam", "changed")])
def test_a_change_around_the_lake_is_flagged(tildas, subject, state):
    set_note(tildas, subject, state, date(2026, 12, 15))

    (flag,) = flag_lakes()

    assert flag.reason == "surroundings"
    assert "Slow movement detected" in flag.text
    assert (flag.compared_from, flag.compared_to) == (date(2026, 11, 15), date(2026, 12, 15))
    assert flag.suggested_level == "advisory"


def test_growth_above_the_watch_limit_still_suggests_advisory(tildas):
    """Watch follows from the weather only (LM-08)."""
    measure(tildas, at(12, 20), 5.6)

    assert flag_lakes()[0].suggested_level == "advisory"


def test_a_lake_back_below_its_past_maximum_is_flagged_for_baseline(immit):
    measure(immit, at(12, 20), 8.5)

    (flag,) = flag_lakes()

    assert (flag.reason, flag.suggested_level) == ("cleared", "baseline")
    assert "below it again" in flag.text
    assert "Dam: Lower on the north side" in flag.text  # the officer sees what is still there


def test_a_lake_raised_for_its_surroundings_is_cleared_when_nothing_moves(tildas, officer):
    set_note(tildas, "slope", "moving", date(2026, 12, 15))
    decide(flag_lakes()[0].pk, officer, True, "Seen on both images.")
    assert flag_lakes() == []

    set_note(tildas, "slope", "stable", date(2026, 12, 20), "No movement detected")

    assert flag_lakes()[0].reason == "cleared"


# ---------- the review queue ----------


def test_a_lake_has_one_open_flag_that_newer_results_update(tildas):
    measure(tildas, at(12, 20), 4.9)
    flag_lakes()
    measure(tildas, at(12, 25), 5.2)

    assert flag_lakes() == []

    flag = open_flags().get()
    assert flag.compared_to == date(2026, 12, 25)
    assert flag.area_to_ha == pytest.approx(5.2)


def test_the_database_refuses_a_second_open_flag(tildas):
    measure(tildas, at(12, 20), 4.9)
    flag = flag_lakes()[0]
    flag.pk = None
    flag._state.adding = True

    with pytest.raises(IntegrityError), transaction.atomic():
        flag.save()


def test_a_flag_is_withdrawn_when_the_reason_is_no_longer_seen(tildas):
    measure(tildas, at(12, 20), 4.9)
    flag_lakes()
    measure(tildas, at(12, 25), 4.3)
    flag_lakes()

    assert not open_flags().exists()
    assert LakeFlag.objects.get(lake=tildas).status == "withdrawn"


def test_flagged_lakes_appear_in_the_queue(client_for, officer, tildas):
    measure(tildas, at(12, 20), 4.9)
    flag_lakes()

    (row,) = client_for(officer).get("/api/monitoring/reviews/").json()["results"]

    assert row["lake"] == "L-003"
    assert row["reason_name"] == "Area above past maximum"
    assert (row["compared_from"], row["compared_to"]) == ("2026-07-15", "2026-12-20")
    assert row["passes"] == {"seen": 1, "of": 3}


def test_reviewers_are_told_and_staff_are_not(officer, admin_user, staff_user, tildas):
    measure(tildas, at(12, 20), 4.9)
    flag_lakes()

    told = set(Notification.objects.values_list("recipient__email", flat=True))
    assert told == {officer.email, admin_user.email}
    assert Notification.objects.first().title == "L-003 Tildas glacier pond waits for review"


# ---------- the level does not change ----------


def test_a_flag_does_not_change_the_level(tildas, immit):
    measure(tildas, at(12, 20), 4.9)
    measure(immit, at(12, 21), 8.5)

    assert len(flag_lakes()) == 2

    assert Lake.objects.get(code="L-003").level == "baseline"
    assert Lake.objects.get(code="L-002").level == "advisory"


# ---------- what was decided is not asked again ----------


def test_a_rejected_area_comes_back_only_after_more_growth(tildas, officer):
    measure(tildas, at(12, 20), 4.9)
    decide(flag_lakes()[0].pk, officer, False, "Snow at the shore.")
    measure(tildas, at(12, 25), 5.0)
    assert flag_lakes() == []

    measure(tildas, at(12, 30), 5.2)

    assert len(flag_lakes()) == 1


def test_a_rejected_change_comes_back_only_when_it_is_newer(tildas, officer):
    set_note(tildas, "slope", "moving", date(2026, 12, 15))
    decide(flag_lakes()[0].pk, officer, False, "Shadow, not movement.")
    assert flag_lakes() == []

    set_note(tildas, "slope", "moving", date(2026, 12, 27))

    assert len(flag_lakes()) == 1


def test_a_refused_return_to_baseline_is_asked_again_after_30_days(immit, officer):
    measure(immit, at(11, 25), 8.5)
    immit.measurements.filter(image__acquired_at__gt=at(11, 26)).delete()
    decide(flag_lakes()[0].pk, officer, False, "Wait for a clear image.")
    measure(immit, at(12, 20), 8.4)
    assert flag_lakes() == []

    measure(immit, at(12, 26), 8.4)

    assert len(flag_lakes()) == 1


def test_an_old_change_is_not_flagged_again_after_the_return_to_baseline(immit, officer):
    """The dam of L-002 changed in November; the officer saw it when he lowered the level."""
    measure(immit, at(12, 20), 8.5)
    decide(flag_lakes()[0].pk, officer, True, "Smaller again.")

    assert flag_lakes() == []


def test_warning_is_not_touched():
    golen = Lake.objects.get(code="L-004")
    measure(golen, at(12, 20), 15.0)

    assert flag_lakes() == []


def test_a_new_lake_without_a_result_is_left_alone(ghizer):
    tildas = Lake.objects.get(code="L-003")
    tildas.measurements.all().delete()

    assert flag_lakes() == []


# ---------- part of the daily job ----------


def test_the_daily_job_flags_lakes(fake_source, tildas):
    fake_source.found = [water(tildas.location.x, tildas.location.y, radius_m=150)]

    run = fetch_images(at(12, 22))

    assert run.status == FetchRun.Status.OK
    assert open_flags().get(lake=tildas).reason == "area"


def test_a_problem_with_the_flags_does_not_stop_the_job(fake_source, monkeypatch):
    def broken(now):
        raise RuntimeError("secret detail")

    monkeypatch.setattr("apps.lakes.fetching.flag_lakes", broken)

    run = fetch_images(at(12, 22))

    assert run.status == FetchRun.Status.PROBLEMS
    assert "Lakes not checked for changes yet" in run.problems[0]
    assert "secret" not in run.problems[0]


# ---------- every reason counts by itself ----------


def test_a_flag_names_every_reason(tildas):
    measure(tildas, at(12, 20), 4.9)
    set_note(tildas, "slope", "moving", date(2026, 12, 15))

    (flag,) = flag_lakes()

    assert flag.reason_names == "Area above past maximum · Surroundings changed"
    assert flag.reasons == {"area": "2026-12-20", "surroundings": "2026-12-15"}
    assert "+6.5%" in flag.text and "Slow movement detected" in flag.text


def test_a_rejected_area_does_not_hide_a_moving_slope(tildas, officer):
    measure(tildas, at(12, 20), 4.9)
    decide(flag_lakes()[0].pk, officer, False, "Snow at the shore.")
    set_note(tildas, "slope", "moving", date(2026, 12, 15))  # older than the rejected image

    (flag,) = flag_lakes()

    assert flag.reason_names == "Surroundings changed"


def test_the_officers_hear_about_a_second_reason(tildas, officer):
    measure(tildas, at(12, 20), 4.9)
    flag_lakes()
    set_note(tildas, "slope", "moving", date(2026, 12, 21))

    assert flag_lakes() == []  # the same flag
    assert flag_lakes() == []

    assert open_flags().get().reasons.keys() == {"area", "surroundings"}
    assert Notification.objects.filter(recipient=officer).count() == 2


def test_a_lake_raised_for_two_reasons_is_cleared_when_both_are_gone(tildas, officer):
    measure(tildas, at(12, 20), 4.9)
    set_note(tildas, "slope", "moving", date(2026, 12, 15))
    decide(flag_lakes()[0].pk, officer, True, "Both seen.")
    measure(tildas, at(12, 22), 4.5)
    assert flag_lakes() == []  # the slope still moves

    set_note(tildas, "slope", "stable", date(2026, 12, 22), "No movement detected")

    assert flag_lakes()[0].reason == "cleared"


# ---------- a sudden loss of water ----------


@pytest.mark.parametrize("code", ["L-001", "L-002", "L-003", "L-004"])  # Watch down to Warning
def test_a_sudden_loss_of_water_is_flagged_at_every_level(code):
    lake = Lake.objects.get(code=code)
    before = lake.measurements.first().area_ha
    measure(lake, at(12, 20), before * 0.5)

    (flag,) = flag_lakes()

    assert (flag.lake, flag.reason, flag.suggested_level) == (lake, "drop", "advisory")
    assert flag.text.startswith("50% smaller than on")
    assert flag.area_from_ha == pytest.approx(before)


def test_a_lake_without_water_is_flagged(tildas):
    measure(tildas, at(12, 20), 0)

    assert flag_lakes()[0].text.startswith("No water seen since")


def test_a_small_loss_is_not_flagged(tildas):
    measure(tildas, at(12, 20), 3.5)

    assert flag_lakes() == []


def test_the_loss_stays_in_the_queue_until_an_officer_decides(tildas):
    measure(tildas, at(12, 20), 1)
    flag_lakes()
    measure(tildas, at(12, 25), 1)
    flag_lakes()

    assert open_flags().get().reason == "drop"


def test_a_decided_loss_is_not_asked_again(tildas, officer):
    measure(tildas, at(12, 20), 2)
    decide(flag_lakes()[0].pk, officer, False, "Ice on the lake.")
    measure(tildas, at(12, 25), 2)
    assert flag_lakes() == []

    measure(tildas, at(12, 27), 1)

    assert flag_lakes()[0].reason == "drop"


def test_a_confirmed_loss_keeps_the_level_for_30_days(badswat, officer):
    """The lake is small now, but it may have burst: neither the weather nor the smaller area
    lowers the level."""
    measure(badswat, at(12, 20), 3)
    lake = decide(flag_lakes()[0].pk, officer, True, "Flood seen in the valley.")

    assert lake.level == "watch"
    assert flag_lakes() == []

    LakeFlag.objects.filter(reason="drop").update(decided_at=at(11, 10))
    assert flag_lakes()[0].reason == "cleared"


def test_an_open_loss_waits_longer_than_a_month(tildas):
    """Nobody decides and the lake stays empty: the flag must not close itself."""
    before = tildas.measurements.first()
    measure(tildas, at(12, 20), 0)
    flag_lakes()

    for month, day in ((1, 10), (1, 25), (3, 1)):
        measure(tildas, at(month, day, year=2027), 0)
        flag_lakes()

    flag = open_flags().get()
    assert (flag.reason, flag.lake) == ("drop", tildas)
    assert flag.area_from_ha == pytest.approx(before.area_ha)
    assert flag.compared_from.year == 2026


def test_an_open_loss_closes_when_the_water_is_back(tildas):
    before = tildas.measurements.first().area_ha
    measure(tildas, at(12, 20), 0)
    flag_lakes()
    measure(tildas, at(2, 20, year=2027), before)

    flag_lakes()

    assert not open_flags().exists()


def test_a_loss_behind_a_month_of_cloud_is_flagged(tildas):
    """The result before the newest one is older than the 30 days."""
    measure(tildas, at(2, 20, year=2027), 1)

    assert flag_lakes()[0].reason == "drop"


def test_a_lake_above_its_past_maximum_is_never_suggested_for_baseline(tildas, officer):
    set_note(tildas, "slope", "moving", date(2026, 12, 15))
    decide(flag_lakes()[0].pk, officer, True, "Seen.")
    set_note(tildas, "slope", "stable", date(2026, 12, 20), "No movement detected")
    measure(tildas, at(12, 20), tildas.past_max_ha * 1.2)
    assert flag_lakes() == []

    measure(tildas, at(12, 22), tildas.past_max_ha * 0.9)

    assert flag_lakes()[0].reason == "cleared"
