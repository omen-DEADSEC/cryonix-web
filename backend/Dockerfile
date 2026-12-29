FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# GeoDjango needs GDAL, GEOS and PROJ (installed with gdal-bin)
# (apt-get upgrade: security fixes for the base system released after the base image was built)
RUN apt-get update \
    && apt-get upgrade -y \
    && apt-get install -y --no-install-recommends binutils gdal-bin libproj-dev \
    && rm -rf /var/lib/apt/lists/*

# Run as a normal user, never as root
RUN groupadd --gid 10001 app && useradd --create-home --uid 10001 --gid 10001 app

WORKDIR /app

# local | production
ARG REQUIREMENTS=production
COPY requirements/ requirements/
RUN pip install --upgrade pip setuptools && pip install -r requirements/${REQUIREMENTS}.txt

COPY --chown=app:app . .

# Collect static files (Django admin, DRF pages) into the image; WhiteNoise serves them.
# These values exist only for this build step; real values come from Kubernetes.
RUN DJANGO_SETTINGS_MODULE=config.settings.production \
    DJANGO_SECRET_KEY=build-only \
    POSTGRES_DB=build POSTGRES_USER=build POSTGRES_PASSWORD=build \
    python manage.py collectstatic --noinput \
    && chown -R app:app /app/staticfiles

USER 10001:10001

EXPOSE 8000

ENV DJANGO_SETTINGS_MODULE=config.settings.production \
    GUNICORN_WORKERS=2 \
    GUNICORN_THREADS=4

# docker-compose overrides this with runserver for local work
CMD ["sh", "-c", "exec gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers ${GUNICORN_WORKERS} --threads ${GUNICORN_THREADS} --timeout 60 --access-logfile - --error-logfile -"]
