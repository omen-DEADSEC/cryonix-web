import pytest

from apps.community import evacuation
from apps.places.models import Village

TOKEN = "phone-one:" + "a" * 100


@pytest.fixture
def village(db):
    """Finds a pilot village by name."""
    return lambda name: Village.objects.select_related("valley").get(name=name)


@pytest.fixture
def badswat(village):
    """Has an active Watch alert and an approved plan in the sample data."""
    return village("Badswat")


@pytest.fixture
def gupis(village):
    """Has no alert in the sample data."""
    return village("Gupis")


@pytest.fixture
def no_plan(monkeypatch):
    """Takes the approved plan of a village away: no_plan("Gupis")."""

    def _no_plan(name):
        routes = {**evacuation.ROUTES, name: {**evacuation.ROUTES[name], "approved_on": None}}
        monkeypatch.setattr(evacuation, "ROUTES", routes)

    return _no_plan


@pytest.fixture
def get(api_client):
    """GET of one part of a village's data, for example get(badswat, "status")."""

    def _get(village, part="", **headers):
        path = f"/api/community/villages/{village.pk}/{part}{'/' if part else ''}"
        return api_client.get(path, headers=headers)

    return _get
