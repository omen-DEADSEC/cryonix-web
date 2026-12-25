"""Request limits of the public forms, counted in the shared cache."""

import logging

from redis.exceptions import RedisError
from rest_framework.throttling import ScopedRateThrottle

logger = logging.getLogger(__name__)


class SharedScopedRateThrottle(ScopedRateThrottle):
    """The limits of the views' `throttle_scope`. When Redis is down, requests are let through:
    people must still be able to sign in, and the account lock (AC-04) does not need Redis."""

    def allow_request(self, request, view):
        try:
            return super().allow_request(request, view)
        except RedisError:
            logger.exception("Request limits are off: Redis does not answer")
            return True
