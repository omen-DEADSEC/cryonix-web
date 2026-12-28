"""Rough positions of the pilot villages, so that the app can suggest the nearest one (CA-01).

Points in the right valley for testing, not survey positions; the person always confirms the
village. Correct them in the Django admin when better ones are known.
"""

from django.contrib.gis.geos import Point
from django.db import migrations

# Village: (longitude, latitude)
POSITIONS = {
    "Gupis": (73.443, 36.228),
    "Tildas": (73.360, 36.251),
    "Rawshan": (73.335, 36.246),
    "Ishkoman": (73.646, 36.546),
    "Immit": (73.694, 36.736),
    "Badswat": (73.596, 36.685),
    "Golen": (71.876, 35.977),
    "Booni": (72.248, 36.277),
}


def add_positions(apps, schema_editor):
    villages = apps.get_model("places", "Village").objects
    for name, position in POSITIONS.items():
        villages.filter(name=name, location__isnull=True).update(
            location=Point(position, srid=4326)
        )


class Migration(migrations.Migration):
    dependencies = [("places", "0002_pilot_valleys")]

    operations = [migrations.RunPython(add_positions, migrations.RunPython.noop)]
