"""Sample audit entries from the Figma design (W25), until other stories write real ones.

They are marked is_sample=True and the page shows them as sample rows. Sprint 1 only.
"""

from datetime import datetime

from django.db import migrations
from django.utils import timezone

SAMPLE_ROWS = [
    ("2026-12-12 10:42", "Duty officer 1", "officer", "alerts",
     "Sent alert on three channels", "Ghizer valley · Watch"),
    ("2026-12-12 10:41", "Duty officer 1", "officer", "levels",
     "Confirmed flagged lake", "L-001 · Badswat upper lake"),
    ("2026-12-12 09:15", "Field coordinator 1", "staff", "alerts",
     "Reset shelter counter", "Badswat school ground"),
    ("2026-12-11 11:30", "System administrator 1", "admin", "users",
     "Invited user", "Field coordinator 2"),
]


def add_samples(apps, schema_editor):
    AuditEntry = apps.get_model("audit", "AuditEntry")
    for when, name, role, category, action, target in SAMPLE_ROWS:
        entry = AuditEntry.objects.create(
            actor_name=name,
            actor_role=role,
            category=category,
            action=action,
            target=target,
            is_sample=True,
        )
        moment = timezone.make_aware(datetime.strptime(when, "%Y-%m-%d %H:%M"))
        AuditEntry.objects.filter(pk=entry.pk).update(created_at=moment)


def remove_samples(apps, schema_editor):
    apps.get_model("audit", "AuditEntry").objects.filter(is_sample=True).delete()


class Migration(migrations.Migration):
    dependencies = [("audit", "0001_initial")]

    operations = [migrations.RunPython(add_samples, remove_samples)]
