"""LM-08 (FC-32): Watch when a flagged lake and dangerous weather come together.

Acceptance criteria:
- Forecast temperature, freezing level and rain are read every day for each flagged lake.
- Watch needs the lake flag and the weather signal together.
- The level goes back when the forecast clears.
"""

from datetime import timedelta

import pytest
from django.core.management import call_command
from django.utils import timezone

from apps.audit.models import AuditEntry
from apps.lakes import weather
from apps.lakes.flags import flag_lakes
from apps.lakes.models import Lake, LakeClimate, WeatherCheck
from apps.lakes.weather import check_weather, is_due, weather_card
from apps.notifications.models import Notification

from .factories import HEAT_WAVE, FakeWeather, at, change_settings, measure, weather_days

pytestmark = pytest.mark.django_db


@pytest.fixture
def badswat_advisory(badswat):
    """L-001 at Advisory, 10.2% above its past maximum: only the weather is missing."""
    Lake.objects.filter(pk=badswat.pk).update(level="advisory")
    badswat.refresh_from_db()
    return badswat


def level_of(lake):
    lake.refresh_from_db(fields=["level"])
    return lake.level


# ---------- read every day for each flagged lake ----------


def test_the_forecast_is_read_for_every_flagged_lake():
    """Advisory or above; the two lakes at Baseline have no flag."""
    assert check_weather() == {"L-001": None, "L-002": None, "L-004": None}

    day = WeatherCheck.objects.get(lake__code="L-001").days[0]
    assert {"max_temp_c", "normal_max_c", "freezing_level_m", "rain_mm"} <= day.keys()


def test_a_lake_that_waits_for_review_is_read_too(tildas):
    measure(tildas, at(12, 20), 4.9)
    weather_before = check_weather()
    flag_lakes()

    assert "L-003" not in weather_before
    assert "L-003" in check_weather()


def test_it_is_due_once_a_day():
    now = timezone.now()
    assert is_due(now)
    check_weather(now=now)

    assert not is_due(now + timedelta(hours=1))
    assert is_due(now + timedelta(hours=24))


def test_a_failed_reading_is_tried_again_on_the_next_run(fake_weather):
    fake_weather.fails = True
    check_weather()
    assert is_due()

    fake_weather.fails = False
    check_weather()

    assert not is_due()
    assert WeatherCheck.objects.get(lake__code="L-001").error == ""


def test_normal_temperatures_are_read_once_per_lake(fake_weather):
    check_weather()
    check_weather()

    assert fake_weather.normals_read == LakeClimate.objects.count() == 3


# ---------- the lake flag and the weather signal together ----------


def test_growth_and_a_heat_wave_give_watch(badswat_advisory):
    check_weather(FakeWeather(HEAT_WAVE))

    assert level_of(badswat_advisory) == "watch"
    check = badswat_advisory.weather_checks.get()
    assert check.text == "Heat wave forecast for 3 days. Freezing level up to 5,200 m."


def test_growth_alone_is_not_enough(badswat_advisory):
    check_weather()

    assert level_of(badswat_advisory) == "advisory"


def test_weather_alone_is_not_enough(immit, tildas):
    """L-002 is only 5.7% above its past maximum, L-003 has no confirmed flag."""
    check_weather(FakeWeather(HEAT_WAVE))

    assert level_of(immit) == "advisory"
    assert level_of(tildas) == "baseline"


@pytest.mark.parametrize(
    ("days", "why"),
    [
        (weather_days([6, 6, 0, 6, 6, 0, 6]), "never three days in a row"),
        (weather_days([4.9] * 7), "below 5 degrees above normal"),
        (weather_days([8] * 7, freezing_level_m=4100), "freezing level below the lake (4,210 m)"),
    ],
)
def test_what_is_not_a_heat_wave(badswat_advisory, days, why):
    check_weather(FakeWeather(days))

    assert level_of(badswat_advisory) == "advisory", why


def test_the_numbers_come_from_the_settings_page(badswat_advisory):
    change_settings(heat_above_normal_c=4, heat_days=2)

    check_weather(FakeWeather(weather_days([0, 4, 4, 0, 0, 0, 0])))

    assert level_of(badswat_advisory) == "watch"


def test_rain_counts_only_when_a_limit_is_set(badswat_advisory):
    wet = FakeWeather(weather_days([0] * 7, rain_mm=60))
    check_weather(wet)
    assert level_of(badswat_advisory) == "advisory"

    change_settings(heavy_rain_mm=50)
    check_weather(wet)

    assert level_of(badswat_advisory) == "watch"
    assert (
        "Heavy rain forecast, up to 60 mm in a day." in badswat_advisory.weather_checks.get().text
    )


def test_the_weather_can_be_left_out_in_settings(badswat_advisory):
    change_settings(watch_needs_weather_risk=False)

    check_weather()

    assert level_of(badswat_advisory) == "watch"


# ---------- the level goes back ----------


def test_watch_ends_when_the_forecast_clears(badswat):
    assert badswat.level == "watch"

    check_weather()

    assert level_of(badswat) == "advisory"


def test_watch_ends_when_the_lake_is_smaller(badswat, fake_weather):
    """Known without a forecast."""
    measure(badswat, at(12, 20), 17.0)
    fake_weather.fails = True

    check_weather()

    assert level_of(badswat) == "advisory"


def test_without_a_forecast_the_level_stays(badswat, fake_weather):
    fake_weather.fails = True

    assert check_weather()["L-001"] == "No answer."

    assert level_of(badswat) == "watch"


def test_an_old_forecast_changes_nothing(badswat):
    check_weather(FakeWeather(HEAT_WAVE), now=timezone.now() - timedelta(days=3))

    weather.apply_weather(badswat)

    assert level_of(badswat) == "watch"
    assert weather_card(badswat)["days"] == []


def test_a_failure_does_not_replace_the_forecast_of_the_day(badswat, fake_weather):
    check_weather(FakeWeather(HEAT_WAVE))
    fake_weather.fails = True
    check_weather()

    assert weather_card(badswat)["is_dangerous"] is True


def test_warning_is_not_touched():
    check_weather()

    assert Lake.objects.get(code="L-004").level == "warning"


def test_one_unexpected_error_does_not_stop_the_other_lakes(monkeypatch, fake_weather):
    good = fake_weather.forecast

    def forecast(lake):
        if lake.code == "L-001":
            raise KeyError("secret detail")
        return good(lake)

    monkeypatch.setattr(fake_weather, "forecast", forecast)

    results = check_weather()

    assert results["L-001"].startswith("Unexpected error (KeyError)")
    assert results["L-002"] is None


# ---------- everybody can see it ----------


def test_the_change_is_in_the_audit_log_as_automatic(client_for, admin_user, badswat):
    check_weather()

    entry = AuditEntry.objects.filter(is_sample=False).get()
    assert (entry.actor, entry.actor_name) == (None, "Cryonix")
    assert entry.action == "Watch ended"
    assert entry.target == "L-001 · Badswat upper lake: Watch → Advisory"
    rows = client_for(admin_user).get("/api/audit-log/").json()["results"]
    assert rows[0]["actor_role_label"] == "Automatic"


def test_users_are_told_about_the_new_level(officer, staff_user, badswat_advisory):
    check_weather(FakeWeather(HEAT_WAVE))

    titles = set(Notification.objects.values_list("recipient__email", "title"))
    text = "L-001 Badswat upper lake is now at Watch"
    assert titles == {(officer.email, text), (staff_user.email, text)}


def test_the_lake_page_gets_the_weather(client_for, officer):
    client = client_for(officer)
    assert client.get("/api/monitoring/lakes/L-001/").json()["weather"] is None

    check_weather(FakeWeather(HEAT_WAVE))

    card = client.get("/api/monitoring/lakes/L-001/").json()["weather"]
    assert card["source"] == "Test"
    assert card["is_dangerous"] is True
    assert len(card["days"]) == 7


# ---------- the commands ----------


def test_the_daily_command_reads_the_weather(fake_source, badswat, capsys):
    call_command("fetch_satellite_images")

    assert "Weather for L-001: forecast saved." in capsys.readouterr().out

    call_command("fetch_satellite_images", "--if-due")

    assert "Weather" not in capsys.readouterr().out


def test_the_daily_command_shows_a_failure(fake_source, fake_weather, capsys):
    fake_weather.fails = True

    call_command("fetch_satellite_images")

    assert "Weather for L-001: No answer." in capsys.readouterr().out


def test_a_demonstration_in_winter(badswat_advisory, capsys):
    call_command("check_weather", "--test-heat-wave")
    assert level_of(badswat_advisory) == "watch"
    assert weather_card(badswat_advisory)["is_sample"] is True
    assert "L-001: forecast saved. Level: Watch." in capsys.readouterr().out

    call_command("check_weather")

    assert level_of(badswat_advisory) == "advisory"
    assert weather_card(badswat_advisory)["is_sample"] is False


def test_the_command_without_a_flagged_lake(capsys):
    Lake.objects.update(level="baseline")

    call_command("check_weather")

    assert "No flagged lake." in capsys.readouterr().out
