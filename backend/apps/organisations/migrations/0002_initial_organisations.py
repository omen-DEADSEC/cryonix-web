"""Organisations of the pilot (Figma W23), linked to the pilot valleys.

GB-DMA covers Gilgit-Baltistan (Ghizer), PDMA Khyber Pakhtunkhwa covers Chitral, AKAH works in
both, and the project team administers all. Administrators can change or add organisations on
the Organisations page.
"""

from django.db import migrations

ORGANISATIONS = [
    ("GB-DMA", "authority", ["Ghizer"], True),
    ("PDMA Khyber Pakhtunkhwa", "authority", ["Chitral"], True),
    ("AKAH", "partner", ["Ghizer", "Chitral"], False),
    ("Project team", "system", ["Ghizer", "Chitral"], True),
]


def add(apps, schema_editor):
    Organisation = apps.get_model("organisations", "Organisation")
    Valley = apps.get_model("places", "Valley")
    for name, kind, valleys, can_send_alerts in ORGANISATIONS:
        organisation, _ = Organisation.objects.get_or_create(
            name=name, defaults={"kind": kind, "can_send_alerts": can_send_alerts}
        )
        organisation.valleys.set(Valley.objects.filter(name__in=valleys))


def remove(apps, schema_editor):
    names = [name for name, *_ in ORGANISATIONS]
    apps.get_model("organisations", "Organisation").objects.filter(
        name__in=names, members__isnull=True
    ).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("organisations", "0001_initial"),
        ("places", "0002_pilot_valleys"),
    ]

    operations = [migrations.RunPython(add, remove)]
