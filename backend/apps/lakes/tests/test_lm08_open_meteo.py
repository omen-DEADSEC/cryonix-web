"""LM-08 (FC-32): what is asked from Open-Meteo and how its answer is read. No test goes to the
internet; `urlopen` is replaced by an answer in the form of the Open-Meteo documentation."""

import io
import json
from datetime import date, timedelta
from urllib.error import URLError
from urllib.parse import parse_qs, urlsplit

import pytest

from apps.lakes import open_meteo
from apps.lakes.weather import WeatherError

pytestmark = pytest.mark.django_db

DAYS = [f"2027-07-0{number}" for number in range(1, 8)]


def forecast_answer(**daily):
    return {
        "elevation": 4100.0,
        "daily": {
            "time": DAYS,
            "temperature_2m_max": [11.5] * 7,
            "precipitation_sum": [2.4] * 7,
            **daily,
        },
        "hourly": {"freezing_level_height": [4000.0] * 12 + [5000.0] * 12 + [4500.0] * 144},
    }


@pytest.fixture
def open_meteo_answers(monkeypatch):
    """Call it with the answer (or an error); it returns the list of requested URLs."""

    def _set(answer):
        urls = []

        def urlopen(url, timeout):
            urls.append(url)
            if isinstance(answer, Exception):
                raise answer
            return io.BytesIO(json.dumps(answer).encode())

        monkeypatch.setattr(open_meteo, "urlopen", urlopen)
        return urls

    return _set


def test_the_forecast_of_the_place_and_height_of_the_lake(badswat, open_meteo_answers):
    urls = open_meteo_answers(forecast_answer())

    forecast = open_meteo.forecast(badswat)

    query = parse_qs(urlsplit(urls[0]).query)
    assert (query["latitude"], query["longitude"]) == (["36.735"], ["73.582"])
    assert query["elevation"] == ["4210"]
    assert query["hourly"] == ["freezing_level_height"]
    assert forecast.days[0] == {
        "date": "2027-07-01",
        "max_temp_c": 11.5,
        "freezing_level_m": 4500,  # mean of the 24 hours
        "rain_mm": 2.4,
    }
    assert (len(forecast.days), forecast.elevation_m) == (7, 4210)


def test_a_new_lake_without_a_height_uses_the_height_of_the_answer(badswat, open_meteo_answers):
    badswat.elevation_m = None
    urls = open_meteo_answers(forecast_answer())

    assert open_meteo.forecast(badswat).elevation_m == pytest.approx(4100)
    assert "elevation" not in parse_qs(urlsplit(urls[0]).query)


@pytest.mark.parametrize(
    ("answer", "text"),
    [
        (URLError("refused"), "did not answer"),
        (TimeoutError(), "did not answer"),
        ({"error": True, "reason": "x"}, "without 'daily'"),
        (forecast_answer(temperature_2m_max=[11.5] * 6 + [None]), "incomplete"),
        (forecast_answer(time=[], temperature_2m_max=[], precipitation_sum=[]), "empty"),
    ],
)
def test_a_bad_answer_is_a_weather_error(badswat, open_meteo_answers, answer, text):
    open_meteo_answers(answer)

    with pytest.raises(WeatherError, match=text):
        open_meteo.forecast(badswat)


def archive_answer(value):
    days = [date(2024, 1, 1) + timedelta(days=number) for number in range(731)]
    return {
        "daily": {
            "time": [day.isoformat() for day in days],
            "temperature_2m_max": [value(day) for day in days],
        }
    }


def test_the_normal_is_a_mean_over_years_and_neighbouring_days(badswat, open_meteo_answers):
    urls = open_meteo_answers(archive_answer(lambda day: 10 if day.year == 2024 else 14))

    first_year, last_year, normals = open_meteo.normals(badswat)

    assert last_year - first_year == 9
    assert f"start_date={first_year}-01-01" in urls[0]
    assert len(normals) == 366
    assert normals["07-15"] == pytest.approx(12)
    assert "02-29" in normals


def test_no_past_temperatures_is_a_weather_error(badswat, open_meteo_answers):
    open_meteo_answers(archive_answer(lambda day: None))
    with pytest.raises(WeatherError, match="too few"):
        open_meteo.normals(badswat)

    open_meteo_answers({"error": True})
    with pytest.raises(WeatherError, match="without"):
        open_meteo.normals(badswat)
