"""Several tries at the same moment (AC-03, AC-04): each one counts.

These tests use real threads with their own database connections. `transaction=True` empties
the database afterwards, so pytest runs them after all other tests.
"""

from concurrent.futures import ThreadPoolExecutor

import pytest
from django.db import connection

from apps.accounts import services, sms
from apps.accounts.models import PhoneVerification, Role, User

from .factories import STAFF_PASSWORD

pytestmark = pytest.mark.django_db(transaction=True)
PHONE = "+923001234567"


def at_once(function, times):
    """Results of calling the function from several threads; an exception counts as a result."""

    def call(_number):
        try:
            return function()
        except Exception as error:
            return error
        finally:
            connection.close()

    with ThreadPoolExecutor(max_workers=times) as pool:
        return list(pool.map(call, range(times)))


@pytest.fixture
def sent(monkeypatch):
    texts = []
    monkeypatch.setattr(sms, "send_sms", lambda phone, text: texts.append(text))
    return texts


def test_five_wrong_passwords_at_once_lock_the_account():
    email = "officer@gbdma.gov.pk"
    User.objects.create_user(email=email, password=STAFF_PASSWORD, role=Role.OFFICER)

    results = at_once(lambda: services.sign_in(email, "wrong"), 8)

    locked = [result for result, _user in results if result == services.SignInResult.LOCKED]
    assert len(locked) == 4  # the fifth wrong try locks it, and three come after it
    assert User.objects.get().is_locked


def test_only_one_code_is_sent(sent):
    results = at_once(lambda: services.send_phone_code(PHONE, "2026-12"), 6)

    assert sum(isinstance(result, services.CodeTooSoonError) for result in results) == 5
    assert len(sent) == PhoneVerification.objects.count() == 1


def test_every_wrong_code_counts(sent):
    User.objects.create_user(phone=PHONE)
    services.send_phone_code(PHONE, "2026-12")

    at_once(lambda: services.sign_in_community_member(PHONE, "no-code"), 8)

    verification = PhoneVerification.objects.get()
    assert verification.attempts == 5
    assert not verification.is_usable
