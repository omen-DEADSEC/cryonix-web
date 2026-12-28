"""Sends one push message through Firebase Cloud Messaging (CA-03), HTTP v1 API.

Needs the key file of a Firebase service account in FIREBASE_CREDENTIALS (README, "Push alerts
on AWS"). https://firebase.google.com/docs/cloud-messaging/send/v1-api
"""

import json
import logging

from django.core.exceptions import ImproperlyConfigured
from google.auth.exceptions import GoogleAuthError
from google.auth.transport.requests import AuthorizedSession
from google.oauth2.service_account import Credentials
from requests import RequestException

from .push import Result, Sender

logger = logging.getLogger(__name__)

SCOPE = "https://www.googleapis.com/auth/firebase.messaging"
SEND_URL = "https://fcm.googleapis.com/v1/projects/{project}/messages:send"
TIMEOUT_SECONDS = 10
KEEP_SECONDS = 12 * 60 * 60  # Firebase tries this long to reach a phone that is offline


def _error_code(answer):
    """Firebase's own code, for example UNREGISTERED, or an empty text."""
    try:
        details = answer.json()["error"].get("details", [])
    except (ValueError, KeyError, AttributeError):
        return ""
    return next((item["errorCode"] for item in details if "errorCode" in item), "")


class FirebaseSender(Sender):
    def __init__(self, key_json):
        try:
            key = json.loads(key_json)
            credentials = Credentials.from_service_account_info(key, scopes=[SCOPE])
            self.url = SEND_URL.format(project=key["project_id"])
        except (ValueError, KeyError) as error:
            # Without the original text: it could show a part of the key
            raise ImproperlyConfigured("FIREBASE_CREDENTIALS is not a valid key file.") from error
        self.session = AuthorizedSession(credentials)

    def send(self, token, data):
        # Data only, so that the app builds the full-screen alert itself, also when it is
        # closed. High priority wakes a phone that sleeps.
        message = {
            "token": token,
            "data": data,
            "android": {"priority": "HIGH", "ttl": f"{KEEP_SECONDS}s"},
        }
        try:
            answer = self.session.post(self.url, json={"message": message}, timeout=TIMEOUT_SECONDS)
        except (RequestException, GoogleAuthError) as error:
            logger.warning("Firebase did not answer (%s)", type(error).__name__)
            return Result.FAILED
        if answer.ok:
            return Result.SENT
        code = _error_code(answer)
        if code == "UNREGISTERED":
            return Result.GONE
        logger.warning("Firebase refused a message: %s %s", answer.status_code, code)
        return Result.FAILED
