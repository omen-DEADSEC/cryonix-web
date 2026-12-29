"""Where satellite images and lake outlines come from.

`settings.LAKE_DATA_SOURCE` names a module with three functions:

    search(valley, since, until) -> list[Scene]   images taken in that period
    download(image)                               fetch one image; raises SourceError
    outlines(image) -> list[Water]                water found in one image; raises SourceError

An image covers the whole valley: a known lake without water in it counts as gone. A source
whose images show only a part of the valley must join them first, or raise SourceError.

Sprint 2 uses `apps.lakes.sample_source` (temporary data). When the model is trained, add a
module with the same three functions that downloads real images and asks the model service for
the outlines, and change the setting. Nothing else has to change. With two or more models,
`agreement.compare_models` turns their outlines of one lake into a `Water` (LM-09).
"""

from dataclasses import dataclass
from datetime import datetime
from importlib import import_module

from django.conf import settings
from django.contrib.gis.geos import MultiPolygon, Polygon

# Scene IDs of the lakes that the trained model mapped in 2020 (model_lakes.py). These images
# show only parts of a valley, so nothing may be concluded from a lake that is missing in them.
MODEL_SCENES = "M1_2020_"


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


@dataclass(frozen=True)
class Water:
    """One water body: its outline, how far the models agree on it (percent), and the parts
    that only some models call water. A single model gives an outline only."""

    outline: Polygon
    agreement_percent: int | None = None
    uncertain: MultiPolygon | None = None


def get_source():
    return import_module(settings.LAKE_DATA_SOURCE)
