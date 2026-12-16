"""Pilot valleys and their villages.

Ghizer and Chitral are the pilot valleys chosen on 1 Nov 2026 (pending supervisor approval);
Hunza is the backup site and not shown as a pilot. Change them in the Django admin later.
"""

from django.db import migrations

PILOTS = [
    {
        "name": "Ghizer",
        "district": "Gupis-Yasin and Ghizer",
        "description": "Gupis–Tildas–Rawshan and Ishkoman–Immit–Badswat.",
        "villages": ["Gupis", "Tildas", "Rawshan", "Ishkoman", "Immit", "Badswat"],
    },
    {
        "name": "Chitral",
        "district": "Lower and Upper Chitral",
        "description": "Golen Gol and Booni Gol.",
        "villages": ["Golen", "Booni"],
    },
]


def add_pilots(apps, schema_editor):
    Valley = apps.get_model("places", "Valley")
    Village = apps.get_model("places", "Village")
    for pilot in PILOTS:
        valley, _ = Valley.objects.update_or_create(
            name=pilot["name"],
            defaults={
                "district": pilot["district"],
                "description": pilot["description"],
                "is_pilot": True,
            },
        )
        for village in pilot["villages"]:
            Village.objects.get_or_create(valley=valley, name=village)


def remove_pilots(apps, schema_editor):
    Valley = apps.get_model("places", "Valley")
    Village = apps.get_model("places", "Village")
    names = [pilot["name"] for pilot in PILOTS]
    Village.objects.filter(valley__name__in=names).delete()
    Valley.objects.filter(name__in=names).delete()


class Migration(migrations.Migration):
    dependencies = [("places", "0001_initial")]

    operations = [migrations.RunPython(add_pilots, remove_pilots)]
