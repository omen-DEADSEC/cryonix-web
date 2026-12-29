"""CA-10 (FC-91): the past alerts of my village.

Acceptance criteria:
- The list shows time, level and message of each alert.
"""

import pytest

pytestmark = pytest.mark.django_db


def history(get, village):
    return get(village, "alerts").json()["results"]


def test_time_level_and_message_of_each_alert(get, badswat):
    (row,) = history(get, badswat)

    assert row["sent_at"].startswith("2026-12-12T10:42")
    assert (row["level"], row["level_name"]) == ("watch", "Watch")
    assert row["message"].startswith("Be ready to move.")
    assert row["what_to_do"].startswith("Get ready to leave.")
    assert (row["valley"], row["lake"]) == ("Ghizer", "Badswat upper lake")


def test_the_newest_is_first(get, village):
    rows = history(get, village("Immit"))

    assert [(row["alert"], row["level"]) for row in rows] == [
        ("A-0012", "watch"),
        ("A-0009", "all_clear"),
        ("A-0009", "advisory"),
    ]


def test_only_the_alerts_of_this_village(get, village):
    assert {row["alert"] for row in history(get, village("Golen"))} == {"A-0011"}


def test_a_village_that_never_got_an_alert(get, gupis):
    assert history(get, gupis) == []


def test_the_history_is_kept_on_the_phone(get, badswat):
    assert get(badswat).json()["alerts"] == history(get, badswat)
