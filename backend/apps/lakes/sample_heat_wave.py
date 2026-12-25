"""An invented heat wave, to show LM-08 in any season (`check_weather --test-heat-wave`).

Three days 8 °C above normal with the freezing level 600 m above the lake. The page marks it
as a test, and the next real reading replaces it.
"""

from datetime import timedelta

from django.utils import timezone

from .weather import Forecast

DAYS = 7
HOT_DAYS = (2, 3, 4)
NORMAL_C = 12.0
UNKNOWN_ELEVATION_M = 4000


def forecast(lake):
    elevation = lake.elevation_m or UNKNOWN_ELEVATION_M
    today = timezone.localdate()
    return Forecast(
        days=[
            {
                "date": (today + timedelta(days=number)).isoformat(),
                "max_temp_c": NORMAL_C + (8 if number in HOT_DAYS else 1),
                "normal_max_c": NORMAL_C,
                "freezing_level_m": elevation + (600 if number in HOT_DAYS else -200),
                "rain_mm": 2.0,
            }
            for number in range(DAYS)
        ],
        elevation_m=elevation,
        source="Test forecast",
        is_sample=True,
    )
