"""Distances on the ground."""

from math import asin, ceil, cos, radians, sin, sqrt

EARTH_RADIUS_M = 6_371_000
# Walking speed on a mountain path with older people and children: 55 m a minute (3.3 km/h).
# A working value taken from the app design (650 m = 12 min), to be checked in the field.
WALKING_M_PER_MINUTE = 55


def distance_m(start, end):
    """Metres between two (longitude, latitude) points."""
    lng1, lat1, lng2, lat2 = map(radians, (*start, *end))
    half = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lng2 - lng1) / 2) ** 2
    return 2 * EARTH_RADIUS_M * asin(sqrt(half))


def length_m(points):
    """Metres along a line of (longitude, latitude) points."""
    return sum(distance_m(start, end) for start, end in zip(points, points[1:], strict=False))


def walking_minutes(metres):
    return ceil(metres / WALKING_M_PER_MINUTE)
