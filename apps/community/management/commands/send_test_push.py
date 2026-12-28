"""Send a sample alert to the registered phones, marked as a test (CA-03, CA-07).

python manage.py send_test_push            # A-0012: Watch for Badswat, Immit and Ishkoman
python manage.py send_test_push A-0011     # Warning for Golen and Booni
python manage.py send_test_push A-0008     # a closed alert: the All clear for Tildas, Rawshan

Without FIREBASE_CREDENTIALS nothing is sent; the command shows how many phones it would reach.
"""

from django.core.management.base import BaseCommand, CommandError

from apps.community.push import send_alert, send_all_clear
from apps.monitoring.services import get_alert


class Command(BaseCommand):
    help = "Send a sample alert to the registered phones, marked as a test."

    def add_arguments(self, parser):
        parser.add_argument("code", nargs="?", default="A-0012", help="Alert code")

    def handle(self, *args, **options):
        alert = get_alert(options["code"])
        if alert is None:
            raise CommandError(f"There is no alert {options['code']}.")
        send = send_all_clear if alert["status"] == "closed" else send_alert
        results = send(alert, is_test=True)
        if not results:
            self.stdout.write("Nothing sent: the mobile app channel is off in Settings.")
        for village, counts in results.items():
            text = ", ".join(f"{count} {result}" for result, count in counts.items())
            self.stdout.write(f"{village}: {text or 'no phone registered'}")
