"""Add the real lakes that the trained model mapped (see apps/lakes/model_lakes.py).

python manage.py import_model_lakes            # add them; a second run changes nothing
python manage.py import_model_lakes --remove   # take them out again
"""

from django.core.management.base import BaseCommand

from apps.lakes.model_lakes import add_model_lakes, remove_model_lakes


class Command(BaseCommand):
    help = "Add the real lakes that the trained model mapped, or remove them again."

    def add_arguments(self, parser):
        parser.add_argument("--remove", action="store_true", help="Take these lakes out again")

    def handle(self, *args, **options):
        if options["remove"]:
            self.stdout.write(f"{remove_model_lakes()} lakes removed.")
            return
        added = add_model_lakes()
        if not added:
            self.stdout.write("The lakes are here already. Nothing changed.")
        for valley, number in added.items():
            self.stdout.write(f"{valley}: {number} lakes added.")
