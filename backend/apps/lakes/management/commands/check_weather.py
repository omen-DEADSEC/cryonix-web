"""Read the weather forecast for the flagged lakes now (LM-08).

python manage.py check_weather                    # the real forecast from Open-Meteo
python manage.py check_weather --test-heat-wave   # an invented heat wave, for a demonstration

The daily job (fetch_satellite_images) reads the forecast too. After a demonstration, run the
command without the option: the real forecast replaces the invented one.
"""

from django.core.management.base import BaseCommand

from apps.lakes import sample_heat_wave
from apps.lakes.models import Lake
from apps.lakes.weather import check_weather


class Command(BaseCommand):
    help = "Read the weather forecast for the flagged lakes and set Advisory or Watch."

    def add_arguments(self, parser):
        parser.add_argument(
            "--test-heat-wave",
            action="store_true",
            help="Use an invented heat wave instead of the real forecast",
        )

    def handle(self, *args, **options):
        source = sample_heat_wave if options["test_heat_wave"] else None
        results = check_weather(source)
        if not results:
            self.stdout.write("No flagged lake.")
        for lake in Lake.objects.filter(code__in=results):
            problem = results[lake.code]
            text = f"{lake.code}: {problem or 'forecast saved.'} Level: {lake.get_level_display()}."
            self.stdout.write(self.style.WARNING(text) if problem else text)
