"""Sending SMS messages.

The SMS gateway is not chosen yet. Until it is, SMS_BACKEND="console" writes each message to
the backend log (visible with `docker compose logs -f backend`). Add a real gateway as a new
backend name here when it is decided.
"""

import logging

from django.conf import settings

logger = logging.getLogger(__name__)


class SmsNotConfiguredError(RuntimeError):
    pass


def send_sms(phone: str, text: str) -> None:
    backend = settings.SMS_BACKEND
    if backend == "console":
        logger.info("SMS to %s: %s", phone, text)
        return
    raise SmsNotConfiguredError(f"Unknown SMS_BACKEND {backend!r}")
