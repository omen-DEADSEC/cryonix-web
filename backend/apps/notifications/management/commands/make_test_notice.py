"""Raise a test event (Sprint 1, sample data): a lake moves up a level, or a node goes silent.

python manage.py make_test_notice lake            # L-001 moves to Watch
python manage.py make_test_notice lake L-004 --level warning
python manage.py make_test_notice node            # R-03 is silent
"""

from django.core.management.base import BaseCommand, CommandError

from apps.notifications import services


class Command(BaseCommand):
    help = "Send a test notification about a sample lake or network node (DR-04)."

    def add_arguments(self, parser):
        parser.add_argument("kind", choices=["lake", "node"])
        parser.add_argument("code", nargs="?", help="Lake or node code (default L-001 / R-03)")
        parser.add_argument(
            "--level", default="watch", choices=sorted(services.LEVEL_NAMES), help="Lake level"
        )

    def handle(self, *args, **options):
        try:
            if options["kind"] == "lake":
                notices = services.lake_flagged(options["code"] or "L-001", options["level"])
            else:
                notices = services.node_silent(options["code"] or "R-03")
        except ValueError as error:
            raise CommandError(str(error)) from error
        self.stdout.write(self.style.SUCCESS(f"Sent {len(notices)} notification(s)."))
