"""Send an email without ever failing the request that caused it."""

import logging

from django.core.mail import send_mail

logger = logging.getLogger(__name__)


def deliver(subject, message, recipients):
    """True when the mail server took the email. A mail server problem is logged, not raised:
    the account, request or notification it is about is already saved."""
    try:
        send_mail(
            subject=subject, message=message, from_email=None, recipient_list=list(recipients)
        )
    except OSError:  # covers smtplib.SMTPException, timeouts and refused connections
        logger.exception("Email %r could not be sent", subject)
        return False
    return True
