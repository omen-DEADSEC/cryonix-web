"""Look for new Sentinel images, download them and map the lakes (LM-01 to LM-03).

python manage.py fetch_satellite_images

Started every day by the CronJob in production; run it by hand on your PC. It ends normally
when downloads fail, because they are saved and tried again on the next run.
"""

from django.core.management.base import BaseCommand

from apps.lakes.fetching import fetch_images


class Command(BaseCommand):
    help = "Fetch new Sentinel-1 and Sentinel-2 images and map the lakes."

    def handle(self, *args, **options):
        run = fetch_images()
        self.stdout.write(
            f"{run.get_status_display()}: {run.new_images} new image(s), "
            f"{run.downloaded} downloaded, {run.failed} failed."
        )
        for problem in run.problems:
            self.stdout.write(self.style.WARNING(problem))
