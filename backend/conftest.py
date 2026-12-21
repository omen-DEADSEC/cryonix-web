"""Shared pytest fixtures for all backend tests."""

import pytest
from django.core.cache import cache
from rest_framework.test import APIClient

from apps.accounts.tests.factories import STAFF_PASSWORD


@pytest.fixture(autouse=True)
def _clear_throttle_counts():
    """Request limits are counted in the cache; every test starts with none used."""
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def make_user(db):
    from apps.accounts.models import Role, User

    def _make(email="officer@gbdma.gov.pk", role=Role.OFFICER, password=STAFF_PASSWORD, **extra):
        extra.setdefault("full_name", "Test Officer")
        return User.objects.create_user(email=email, password=password, role=role, **extra)

    return _make


@pytest.fixture
def officer(make_user):
    return make_user()


@pytest.fixture
def admin_user(make_user):
    from apps.accounts.models import Role

    return make_user(email="admin@cryonix.pk", role=Role.ADMIN, full_name="System Admin")


@pytest.fixture
def akah(db):
    """Partner organisation that covers both pilot valleys (data migration)."""
    from apps.organisations.models import Organisation

    return Organisation.objects.get(name="AKAH")


@pytest.fixture
def staff_user(make_user, akah):
    from apps.accounts.models import Role

    return make_user(
        email="staff@akah.org", role=Role.STAFF, full_name="Field Coordinator", organisation=akah
    )


@pytest.fixture
def community_user(db):
    from apps.accounts.models import User

    return User.objects.create_user(phone="+923001112233", full_name="Community Member")


@pytest.fixture
def client_for(api_client):
    """An API client signed in as the given user."""

    def _client(user):
        api_client.force_authenticate(user)
        return api_client

    return _client


@pytest.fixture
def ghizer(db):
    from apps.places.models import Valley

    return Valley.objects.get(name="Ghizer")


@pytest.fixture
def chitral(db):
    from apps.places.models import Valley

    return Valley.objects.get(name="Chitral")


@pytest.fixture
def pilot_village(db):
    """A village in a pilot valley (the pilot data migration has already added some)."""
    from apps.places.models import Village

    return Village.objects.filter(valley__is_pilot=True).order_by("id").first()
