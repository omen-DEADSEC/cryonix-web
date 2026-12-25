"""Look for new Sentinel images, download them and map the lakes (LM-01 to LM-03).

python manage.py fetch_satellite_images            # now
python manage.py fetch_satellite_images --if-due   # only when the time in Settings has passed

The CronJob in production uses --if-due; run it without on your PC. It ends normally when
downloads fail, because they are saved and tried again on the next run.
"""

from django.core.management.base import BaseCommand

from apps.lakes.fetching import fetch_images, is_due


class Command(BaseCommand):
    help = "Fetch new Sentinel-1 and Sentinel-2 images and map the lakes."

    def add_arguments(self, parser):
        parser.add_argument(
            "--if-due",
            action="store_true",
            help='Do nothing before "Satellite check every (hours)" of the Settings page',
        )

    def handle(self, *args, **options):
        if options["if_due"] and not is_due():
            self.stdout.write("Not due yet.")
            return
        run = fetch_images()
        self.stdout.write(
            f"{run.get_status_display()}: {run.new_images} new image(s), "
            f"{run.downloaded} downloaded, {run.failed} failed."
        )
        for problem in run.problems:
            self.stdout.write(self.style.WARNING(problem))
