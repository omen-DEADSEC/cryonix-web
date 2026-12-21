"""Valley list for the dashboard's valley picker, reports (DR-03) and settings (DR-05)."""

import pytest
from django.urls import reverse

pytestmark = pytest.mark.django_db

URL = reverse("valleys:list")


def test_lists_valleys_with_their_village_count(client_for, officer):
    valleys = client_for(officer).get(URL).json()

    by_name = {valley["name"]: valley for valley in valleys}
    assert by_name["Ghizer"]["village_count"] == 6
    assert by_name["Chitral"]["village_count"] == 2
    assert all(valley["is_pilot"] for valley in valleys)


def test_community_members_may_not_list_dashboard_valleys(client_for, community_user):
    assert client_for(community_user).get(URL).status_code == 403
