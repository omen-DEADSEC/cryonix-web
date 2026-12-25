"""Where the models disagree on a lake outline (LM-09).

agreement = ground that every model calls water / ground that any model calls water
uncertain = ground that only some of the models call water

The outline itself is that of the first model (the best one in the evaluation).
"""

from functools import reduce

from django.conf import settings
from django.contrib.gis.geos import MultiPolygon, Polygon

from .source import Water


def polygons_of(shape):
    """The polygons in a result of a GEOS operation as one MultiPolygon, or None. Lines and
    points, where two outlines only touch, are dropped."""
    parts = [shape] if isinstance(shape, Polygon) else list(shape)
    polygons = [part for part in parts if isinstance(part, Polygon) and not part.empty]
    return MultiPolygon(polygons, srid=4326) if polygons else None


def compare_models(outlines):
    """`outlines`: the outline of the same lake by each model, the best model first."""
    everywhere = reduce(lambda first, second: first.intersection(second), outlines)
    anywhere = reduce(lambda first, second: first.union(second), outlines)
    return Water(
        outline=outlines[0],
        agreement_percent=round(everywhere.area / anywhere.area * 100),
        uncertain=polygons_of(anywhere.difference(everywhere)),
    )


def needs_review(agreement_percent):
    """A lake with low confidence carries the label "needs review"."""
    return agreement_percent is not None and agreement_percent < settings.LAKE_MIN_AGREEMENT
