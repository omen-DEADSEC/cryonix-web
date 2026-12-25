"""The daily job: new Sentinel images, lake maps, flags and ranks (LM-01 to LM-06, LM-10), then
the weather forecast for the flagged lakes (LM-08).

python manage.py fetch_satellite_images            # now
python manage.py fetch_satellite_images --if-due   # only when the time in Settings has passed

The CronJob in production uses --if-due; run it without on your PC. It ends normally when
downloads or forecasts fail, because they are saved and tried again on the next run.
"""

from django.core.management.base import BaseCommand

from apps.lakes import weather
from apps.lakes.fetching import fetch_images, is_due


class Command(BaseCommand):
    help = "Fetch new Sentinel images, map and flag the lakes, and read the weather forecast."

    def add_arguments(self, parser):
        parser.add_argument(
            "--if-due",
            action="store_true",
            help='Do nothing before "Satellite check every (hours)" of the Settings page',
        )

    def handle(self, *args, **options):
        always = not options["if_due"]
        if always or is_due():
            self._images()
        else:
            self.stdout.write("Not due yet.")
        if always or weather.is_due():
            self._weather()

    def _images(self):
        run = fetch_images()
        self.stdout.write(
            f"{run.get_status_display()}: {run.new_images} new image(s), "
            f"{run.downloaded} downloaded, {run.failed} failed."
        )
        for problem in run.problems:
            self.stdout.write(self.style.WARNING(problem))

    def _weather(self):
        for code, problem in weather.check_weather().items():
            if problem:
                self.stdout.write(self.style.WARNING(f"Weather for {code}: {problem}"))
            else:
                self.stdout.write(f"Weather for {code}: forecast saved.")
