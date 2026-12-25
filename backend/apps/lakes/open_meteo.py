"""Weather forecast and normal temperatures from Open-Meteo (LM-08).

Free without a key for non-commercial projects, up to 10,000 calls a day; the data licence is
CC BY 4.0, so the pages name the source (https://open-meteo.com/en/terms). The forecast
combines the best weather models for the place. Open-Meteo's ECMWF model alone has no freezing
level, which the heat rule needs.
"""

import json
from datetime import date, timedelta
from statistics import mean
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import urlopen

from django.utils import timezone

from .weather import Forecast, WeatherError

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
SOURCE = "Open-Meteo"
FORECAST_DAYS = 7
NORMAL_YEARS = 10
NORMAL_WINDOW_DAYS = 7  # a normal is the mean of this many days before and after, every year
TIMEOUT_SECONDS = 30
HOURS = 24
LEAP_YEAR = 2024  # has every day of the year


def _ask(url, lake, **parameters):
    query = {
        "latitude": round(lake.location.y, 4),
        "longitude": round(lake.location.x, 4),
        "timezone": "Asia/Karachi",
        **parameters,
    }
    if lake.elevation_m:
        query["elevation"] = lake.elevation_m
    try:
        with urlopen(f"{url}?{urlencode(query)}", timeout=TIMEOUT_SECONDS) as answer:
            return json.load(answer)
    except (URLError, TimeoutError, ValueError) as error:
        raise WeatherError(f"{SOURCE} did not answer ({type(error).__name__}).") from error


def _complete(values, count):
    if len(values) < count or None in values[:count]:
        raise WeatherError(f"{SOURCE} sent an incomplete forecast.")
    return values[:count]


def forecast(lake):
    answer = _ask(
        FORECAST_URL,
        lake,
        daily="temperature_2m_max,precipitation_sum",
        hourly="freezing_level_height",
        forecast_days=FORECAST_DAYS,
    )
    try:
        dates = answer["daily"]["time"]
        highest = _complete(answer["daily"]["temperature_2m_max"], len(dates))
        rain = _complete(answer["daily"]["precipitation_sum"], len(dates))
        freezing = _complete(answer["hourly"]["freezing_level_height"], len(dates) * HOURS)
        elevation = lake.elevation_m or answer["elevation"]
    except KeyError as error:
        raise WeatherError(f"{SOURCE} sent an answer without {error}.") from error
    if not dates:
        raise WeatherError(f"{SOURCE} sent an empty forecast.")
    return Forecast(
        days=[
            {
                "date": day,
                "max_temp_c": highest[number],
                "freezing_level_m": round(mean(freezing[number * HOURS : (number + 1) * HOURS])),
                "rain_mm": rain[number],
            }
            for number, day in enumerate(dates)
        ],
        elevation_m=elevation,
        source=SOURCE,
    )


def _normal_of_each_day(dates, highest):
    by_day = {}
    for day, value in zip(dates, highest, strict=True):
        if value is not None:
            by_day.setdefault(day[5:], []).append(value)
    first = date(LEAP_YEAR, 1, 1)
    year = [(first + timedelta(days=number)).strftime("%m-%d") for number in range(366)]
    normals = {}
    for number, day in enumerate(year):
        window = range(number - NORMAL_WINDOW_DAYS, number + NORMAL_WINDOW_DAYS + 1)
        values = [value for near in window for value in by_day.get(year[near % len(year)], [])]
        if not values:
            raise WeatherError(f"{SOURCE} sent too few past temperatures.")
        normals[day] = round(mean(values), 1)
    return normals


def normals(lake):
    """(first year, last year, {"MM-DD": normal highest temperature}) of the last ten years."""
    last_year = timezone.localdate().year - 1
    first_year = last_year - NORMAL_YEARS + 1
    answer = _ask(
        ARCHIVE_URL,
        lake,
        daily="temperature_2m_max",
        start_date=f"{first_year}-01-01",
        end_date=f"{last_year}-12-31",
    )
    try:
        daily = answer["daily"]
        return (
            first_year,
            last_year,
            _normal_of_each_day(daily["time"], daily["temperature_2m_max"]),
        )
    except KeyError as error:
        raise WeatherError(f"{SOURCE} sent an answer without {error}.") from error
