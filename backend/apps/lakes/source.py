"""Where satellite images and lake outlines come from.

`settings.LAKE_DATA_SOURCE` names a module with three functions:

    search(valley, since, until) -> list[Scene]   images taken in that period
    download(image)                               fetch one image; raises SourceError
    outlines(image) -> list[Polygon]              water outlines in one image; raises SourceError

Sprint 2 uses `apps.lakes.sample_source` (temporary data). When the model is trained, add a
module with the same three functions that downloads real images and asks the model service for
the outlines, and change the setting. Nothing else has to change.
"""

from dataclasses import dataclass
from datetime import datetime
from importlib import import_module

from django.conf import settings
from django.contrib.gis.geos import MultiPolygon


class SourceError(Exception):
    """The image source or the model could not answer; try again later."""


@dataclass(frozen=True)
class Scene:
    scene_id: str
    sensor: str
    acquired_at: datetime
    cloud_percent: int | None = None
    clouds: MultiPolygon | None = None
    is_sample: bool = False


def get_source():
    return import_module(settings.LAKE_DATA_SOURCE)
