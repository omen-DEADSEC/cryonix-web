"""Everything that has to happen by itself. On AWS a CronJob starts it every hour
(infra/k8s/overlays/production/fetch-images-cronjob.yaml).

- Satellite images, lake maps, flags and ranks, and the weather forecast, when they are due
  (fetch_satellite_images --if-due).
- One notification for every node that became silent (DR-04).
- One notification for every active alert that is higher than its lake.
"""

from django.core.management import call_command
from django.core.management.base import BaseCommand

from apps.monitoring.issues import check_alerts, check_nodes


class Command(BaseCommand):
    help = "The hourly job: images, lakes and weather when due, silent nodes, alerts to check."

    def handle(self, *args, **options):
        # Each step runs even when the one before it breaks. The error still ends the job, so
        # that Kubernetes shows it as failed.
        try:
            call_command("fetch_satellite_images", if_due=True, stdout=self.stdout)
        finally:
            try:
                for code in check_nodes():
                    self.stdout.write(f"Node {code} is silent: officers told.")
            finally:
                for code in check_alerts():
                    self.stdout.write(f"Alert {code} is higher than its lake: officers told.")
