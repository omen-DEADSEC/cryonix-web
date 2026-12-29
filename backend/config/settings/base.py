"""Settings shared by every environment. Values come from environment variables (.env)."""

from pathlib import Path
from urllib.parse import urlsplit

import environ

BASE_DIR = Path(__file__).resolve().parent.parent.parent

env = environ.Env(
    DJANGO_DEBUG=(bool, False),
    DJANGO_ALLOWED_HOSTS=(list, []),
    CORS_ALLOWED_ORIGINS=(list, []),
    CSRF_TRUSTED_ORIGINS=(list, []),
)

SECRET_KEY = env("DJANGO_SECRET_KEY")
DEBUG = env("DJANGO_DEBUG")
ALLOWED_HOSTS = env("DJANGO_ALLOWED_HOSTS")

# The public address of this environment (e.g. cryonix.13.233.10.20.nip.io on AWS).
# Set once per environment; it is added to ALLOWED_HOSTS and CSRF_TRUSTED_ORIGINS below.
PUBLIC_HOST = env("DJANGO_PUBLIC_HOST", default="")
if PUBLIC_HOST:
    ALLOWED_HOSTS = [*ALLOWED_HOSTS, PUBLIC_HOST]

# ---------- Applications ----------
DJANGO_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.gis",
]

THIRD_PARTY_APPS = [
    "rest_framework",
    "rest_framework.authtoken",
    "corsheaders",
]

# Cryonix apps: add each new module here
LOCAL_APPS = [
    "apps.core",
    "apps.places",
    "apps.accounts",
    "apps.organisations",
    # Dashboard stories DR-03 to DR-06
    "apps.audit",
    "apps.system_settings",
    "apps.lakes",
    "apps.monitoring",
    "apps.notifications",
    "apps.reports",
    "apps.community",
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

# ---------- Database: PostgreSQL + PostGIS ----------
DATABASES = {
    "default": {
        "ENGINE": "django.contrib.gis.db.backends.postgis",
        "NAME": env("POSTGRES_DB"),
        "USER": env("POSTGRES_USER"),
        "PASSWORD": env("POSTGRES_PASSWORD"),
        "HOST": env("POSTGRES_HOST", default="localhost"),
        "PORT": env("POSTGRES_PORT", default="5432"),
    }
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ---------- Users and sign-in ----------
AUTH_USER_MODEL = "accounts.User"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# ---------- Language and time ----------
LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Karachi"
USE_I18N = True
USE_TZ = True

# ---------- Static and uploaded files ----------
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

# ---------- Django REST Framework ----------
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "apps.accounts.authentication.ExpiringTokenAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    # Limits for the public forms, per IP address (views set throttle_scope)
    "DEFAULT_THROTTLE_CLASSES": ["apps.core.throttling.SharedScopedRateThrottle"],
    # One proxy (the Gateway) sits in front of Django. Only the address that it adds counts;
    # addresses that the visitor writes in X-Forwarded-For are ignored.
    "NUM_PROXIES": 1,
    "DEFAULT_THROTTLE_RATES": {
        "account_request": env("THROTTLE_ACCOUNT_REQUEST", default="5/hour"),
        "phone_code": env("THROTTLE_PHONE_CODE", default="10/hour"),
        # Trying codes; high enough for the many phones behind one address of a mobile network
        "phone_sign_in": env("THROTTLE_PHONE_SIGN_IN", default="60/minute"),
        "sign_in": env("THROTTLE_SIGN_IN", default="30/minute"),
        "password_reset": env("THROTTLE_PASSWORD_RESET", default="10/hour"),
        # High on purpose: many phones of one mobile network share one address
        "push_device": env("THROTTLE_PUSH_DEVICE", default="1000/hour"),
    },
}

# ---------- Cache: counts of the request limits, shared by all backend pods ----------
# Redis database 1 (Celery uses 0). Without REDIS_URL each process counts on its own.
if env("REDIS_URL", default=""):
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.redis.RedisCache",
            "LOCATION": urlsplit(env("REDIS_URL"))._replace(path="/1").geturl(),
            "OPTIONS": {"socket_connect_timeout": 2, "socket_timeout": 2},
        }
    }

# ---------- Accounts (AC-02 to AC-05) ----------
# The Django admin uses the same lock after wrong passwords as the dashboard
AUTHENTICATION_BACKENDS = ["apps.accounts.authentication.LockingBackend"]
# A sign-in ends after this many days, counted from the last time the password was entered
SIGN_IN_DAYS = 30
# AC-04: wrong passwords in a row before the account is locked, and for how long
SIGN_IN_MAX_ATTEMPTS = 5
SIGN_IN_LOCK_MINUTES = 15
# AC-05: a reset link ends after 30 minutes (and works once: it stops when the password changes)
PASSWORD_RESET_TIMEOUT = 30 * 60
# AC-06: the link in the "your account is ready" email ends after 24 hours (and works once)
ACCOUNT_SETUP_HOURS = 24
# AC-03: SMS codes for community sign-up
PHONE_CODE_VALID_MINUTES = 5
PHONE_CODE_MAX_ATTEMPTS = 5
PHONE_CODE_RESEND_SECONDS = 60
SMS_BACKEND = env("SMS_BACKEND", default="console")
# AC-02: staff must use an official address, not a personal mailbox
ACCOUNT_REQUEST_BLOCKED_EMAIL_DOMAINS = env.list(
    "ACCOUNT_REQUEST_BLOCKED_EMAIL_DOMAINS",
    default=[
        "gmail.com",
        "googlemail.com",
        "yahoo.com",
        "hotmail.com",
        "outlook.com",
        "live.com",
        "icloud.com",
        "aol.com",
        "proton.me",
        "protonmail.com",
    ],
)

# Address of the React app, used in links inside emails (AC-05).
# Uses https once the site has a certificate (DJANGO_HTTPS=True, see production.py).
_public_scheme = "https" if env.bool("DJANGO_HTTPS", default=False) else "http"
FRONTEND_URL = env(
    "FRONTEND_URL",
    default=f"{_public_scheme}://{PUBLIC_HOST}" if PUBLIC_HOST else "http://localhost:5173",
)

# ---------- Email (Django 6.1 MAILERS) ----------
# Locally emails are printed in the backend log. On AWS set EMAIL_URL, for example
# smtp+tls://user:password@email-smtp.ap-southeast-2.amazonaws.com:587
_email = env.email_url("EMAIL_URL", default="consolemail://")
_smtp_options = {
    "host": _email.get("EMAIL_HOST", ""),
    "port": _email.get("EMAIL_PORT"),
    "username": _email.get("EMAIL_HOST_USER", ""),
    "password": _email.get("EMAIL_HOST_PASSWORD", ""),
    "use_tls": _email.get("EMAIL_USE_TLS", False),
    "use_ssl": _email.get("EMAIL_USE_SSL", False),
    "timeout": 10,
}
MAILERS = {
    "default": {
        "BACKEND": _email["EMAIL_BACKEND"],
        "OPTIONS": _smtp_options if _email["EMAIL_BACKEND"].endswith("smtp.EmailBackend") else {},
    },
}
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", default="Cryonix <no-reply@cryonix.local>")
# Extra addresses told about new account requests, besides active administrators
ADMINS = [("Cryonix admin", email) for email in env.list("CRYONIX_ADMIN_EMAILS", default=[])]

# ---------- CORS / CSRF ----------
CORS_ALLOWED_ORIGINS = env("CORS_ALLOWED_ORIGINS")
CSRF_TRUSTED_ORIGINS = env("CSRF_TRUSTED_ORIGINS")
if PUBLIC_HOST:
    CSRF_TRUSTED_ORIGINS = [
        *CSRF_TRUSTED_ORIGINS,
        f"http://{PUBLIC_HOST}",
        f"https://{PUBLIC_HOST}",
    ]

# ---------- Celery ----------
CELERY_BROKER_URL = env("REDIS_URL", default="redis://localhost:6379/0")
CELERY_RESULT_BACKEND = CELERY_BROKER_URL
CELERY_TIMEZONE = TIME_ZONE

# ---------- Other services ----------
MODEL_SERVICE_URL = env("MODEL_SERVICE_URL", default="http://localhost:8001")

# ---------- Satellite images and lakes (LM-01 to LM-03) ----------
# Module that delivers images and lake outlines (see apps/lakes/source.py). Sample data until
# the model is trained.
LAKE_DATA_SOURCE = "apps.lakes.sample_source"
LAKE_MIN_AREA_HA = 1  # 0.01 km2; smaller water bodies are left out
LAKE_SUDDEN_DROP_PERCENT = 30  # smaller by this much within 30 days: an officer looks at it
LAKE_CLOUD_LIMIT = 0.2  # a lake with this share under cloud counts as hidden
LAKE_RADAR_WINDOW_DAYS = 3  # a radar image this close in time stands in for a cloudy one
LAKE_MIN_AGREEMENT = 70  # percent; below it a lake carries the label "needs review" (LM-09)
IMAGE_SEARCH_OVERLAP_DAYS = 7  # look back, because some images are published late
IMAGE_MAX_ATTEMPTS = 5  # then a download is given up and shown as failed

# Module that delivers the weather forecast (see apps/lakes/weather.py)
WEATHER_SOURCE = "apps.lakes.open_meteo"

# ---------- Push alerts to the community app (CA-03) ----------
# The key file (JSON) of a Firebase service account, as text. Empty = push is switched off.
FIREBASE_CREDENTIALS = env("FIREBASE_CREDENTIALS", default="")

# ---------- Logging: everything to stdout, so Docker and Kubernetes collect it ----------
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "plain": {"format": "%(asctime)s %(levelname)s %(name)s %(message)s"},
    },
    "handlers": {
        "console": {"class": "logging.StreamHandler", "formatter": "plain"},
    },
    "root": {"handlers": ["console"], "level": env("DJANGO_LOG_LEVEL", default="INFO")},
}
