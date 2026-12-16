"""AC-01 (FC-14): a site visitor can read a public page about Cryonix.

Acceptance criteria:
- The page opens without signing in.
- It explains the purpose, the pilot valleys and that official warnings come from the authorities.
"""

import pytest
from django.urls import reverse

from apps.places.models import Valley

pytestmark = pytest.mark.django_db

URL = reverse("core:about")


def test_opens_without_signing_in(api_client):
    response = api_client.get(URL)

    assert response.status_code == 200


def test_ignores_a_stale_token(api_client):
    """A visitor with an old token in the browser still sees the public page."""
    api_client.credentials(HTTP_AUTHORIZATION="Token no-longer-valid")

    response = api_client.get(URL)

    assert response.status_code == 200


def test_explains_the_purpose(api_client):
    body = api_client.get(URL).json()

    assert body["name"] == "Cryonix"
    assert "glacial lakes" in body["purpose"]
    assert len(body["features"]) == 3


def test_lists_the_pilot_valleys_with_their_villages(api_client):
    body = api_client.get(URL).json()

    valleys = {valley["name"]: valley for valley in body["pilot_valleys"]}
    assert set(valleys) == {"Chitral", "Ghizer"}
    assert "Gupis" in valleys["Ghizer"]["villages"]
    assert "Booni" in valleys["Chitral"]["villages"]


def test_leaves_out_valleys_that_are_not_in_the_pilot(api_client):
    Valley.objects.create(name="Hunza", district="Hunza", is_pilot=False)

    body = api_client.get(URL).json()

    assert "Hunza" not in [valley["name"] for valley in body["pilot_valleys"]]


def test_says_official_warnings_come_from_the_authorities(api_client):
    notice = api_client.get(URL).json()["official_warnings_notice"]

    assert "Official warnings come only from the authorities" in notice
    assert "does not issue warnings on its own" in notice
