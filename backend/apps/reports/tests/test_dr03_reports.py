"""DR-03 (FC-94): an authority officer produces reports on lakes, exposure and alerts.

Acceptance criteria:
- A report is made for a chosen valley and date range.
- It can be saved as PDF and CSV.

Sprint 1: the rows come from the sample data in apps/monitoring/sample_data.py.
"""

import csv
import io

import pytest
from django.urls import reverse

from apps.reports.catalogue import REPORTS

pytestmark = pytest.mark.django_db

DECEMBER = {"start": "2026-12-01", "end": "2026-12-16"}


def download(client, key, valley, file_type="csv", **dates):
    params = {"valley": valley.pk, "file_type": file_type, **DECEMBER, **dates}
    return client.get(reverse("reports:download", args=[key]), params)


def csv_rows(response):
    text = response.content.decode("utf-8-sig")
    return list(csv.reader(io.StringIO(text)))


# ---------- the report list ----------


def test_lists_the_six_reports_of_the_design(client_for, officer):
    keys = [item["key"] for item in client_for(officer).get(reverse("reports:list")).json()]

    assert keys == [
        "lake-status",
        "evacuation-plan",
        "assembly-points",
        "alert-delivery",
        "network-health",
        "exposure-summary",
    ]


# ---------- saved as PDF and CSV ----------


@pytest.mark.parametrize("key", list(REPORTS))
def test_every_report_is_saved_as_pdf(client_for, officer, ghizer, key):
    response = download(client_for(officer), key, ghizer, file_type="pdf")

    assert response.status_code == 200
    assert response["Content-Type"] == "application/pdf"
    assert response.content.startswith(b"%PDF-")
    assert (
        f'filename="cryonix-{key}-ghizer-2026-12-01-2026-12-16.pdf"'
        in (response["Content-Disposition"])
    )


@pytest.mark.parametrize("key", list(REPORTS))
def test_every_report_is_saved_as_csv_with_its_columns(client_for, officer, ghizer, key):
    response = download(client_for(officer), key, ghizer)

    assert response.status_code == 200
    assert response["Content-Type"].startswith("text/csv")
    assert csv_rows(response)[0] == [heading for heading, _ in REPORTS[key].columns]


# ---------- for a chosen valley ----------


def test_report_holds_only_the_chosen_valley(client_for, officer, ghizer, chitral):
    client = client_for(officer)

    ghizer_lakes = {row[0] for row in csv_rows(download(client, "lake-status", ghizer))[1:]}
    chitral_lakes = {row[0] for row in csv_rows(download(client, "lake-status", chitral))[1:]}

    assert ghizer_lakes == {"L-001", "L-002", "L-003"}
    assert chitral_lakes == {"L-004", "L-005"}


def test_pdf_names_the_valley_and_dates_and_marks_sample_data(
    client_for, officer, ghizer, monkeypatch
):
    # Without compression the page text can be read in the PDF bytes
    monkeypatch.setattr("reportlab.rl_config.pageCompression", 0)

    pdf = download(client_for(officer), "lake-status", ghizer, file_type="pdf").content

    assert b"Lake status report" in pdf
    assert b"Ghizer valley" in pdf
    assert b"01 Dec 2026 to 16 Dec 2026" in pdf
    assert b"Sample data" in pdf
    assert b"L-001" in pdf


# ---------- for a chosen date range ----------


def test_alerts_outside_the_date_range_are_left_out(client_for, officer, ghizer):
    rows = csv_rows(download(client_for(officer), "alert-delivery", ghizer))[1:]

    assert {row[0] for row in rows} == {"A-0012"}  # A-0009 was sent on 30 November


def test_a_longer_range_includes_older_alerts(client_for, officer, ghizer):
    rows = csv_rows(download(client_for(officer), "alert-delivery", ghizer, start="2026-11-01"))

    assert {row[0] for row in rows[1:]} == {"A-0012", "A-0009"}


def test_lakes_without_a_pass_in_the_range_are_left_out(client_for, officer, ghizer):
    rows = csv_rows(download(client_for(officer), "lake-status", ghizer, start="2026-12-10"))

    assert {row[0] for row in rows[1:]} == {"L-001", "L-002"}  # L-003's last pass: 7 Dec


def test_silent_minutes_count_only_inside_the_range(client_for, officer, ghizer):
    december = csv_rows(download(client_for(officer), "network-health", ghizer))
    november = csv_rows(
        download(
            client_for(officer), "network-health", ghizer, start="2026-11-01", end="2026-11-30"
        )
    )

    relay_december = next(row for row in december if row[0] == "R-03")
    relay_november = next(row for row in november if row[0] == "R-03")
    assert relay_december[5:] == ["1", "330"]  # 9 Dec, 02:00 to 07:30
    assert relay_november[5:] == ["0", "0"]


def test_empty_range_gives_a_file_with_headings_only(client_for, officer, ghizer):
    rows = csv_rows(
        download(
            client_for(officer), "alert-delivery", ghizer, start="2025-01-01", end="2025-01-31"
        )
    )

    assert len(rows) == 1


def test_empty_pdf_still_downloads(client_for, officer, ghizer):
    response = download(
        client_for(officer), "alert-delivery", ghizer, "pdf", start="2025-01-01", end="2025-01-31"
    )

    assert response.status_code == 200
    assert response.content.startswith(b"%PDF-")


# ---------- the choices are checked ----------


def test_end_before_start_is_refused(client_for, officer, ghizer):
    response = download(
        client_for(officer), "lake-status", ghizer, start="2026-12-16", end="2026-12-01"
    )

    assert response.status_code == 400
    assert "on or after the start date" in response.json()["end"][0]


def test_range_longer_than_a_year_is_refused(client_for, officer, ghizer):
    response = download(client_for(officer), "lake-status", ghizer, start="2025-01-01")

    assert response.status_code == 400
    assert "one year or less" in response.json()["end"][0]


@pytest.mark.parametrize(
    ("params", "field"),
    [
        ({"valley": 99999}, "valley"),
        ({"start": "16-12-2026"}, "start"),
        ({"file_type": "xlsx"}, "file_type"),
    ],
)
def test_wrong_choices_are_refused(client_for, officer, ghizer, params, field):
    query = {"valley": ghizer.pk, "file_type": "csv", **DECEMBER, **params}

    response = client_for(officer).get(reverse("reports:download", args=["lake-status"]), query)

    assert response.status_code == 400
    assert field in response.json()


def test_missing_choices_are_listed(client_for, officer):
    response = client_for(officer).get(reverse("reports:download", args=["lake-status"]))

    assert response.status_code == 400
    assert set(response.json()) == {"valley", "start", "end", "file_type"}


def test_unknown_report_is_not_found(client_for, officer, ghizer):
    assert download(client_for(officer), "no-such-report", ghizer).status_code == 404


# ---------- who may make reports ----------


def test_admin_and_organisation_staff_may_make_reports(client_for, admin_user, staff_user, ghizer):
    assert download(client_for(admin_user), "lake-status", ghizer).status_code == 200
    assert download(client_for(staff_user), "lake-status", ghizer).status_code == 200


def test_community_members_may_not(client_for, community_user, ghizer):
    assert download(client_for(community_user), "lake-status", ghizer).status_code == 403


def test_signing_in_is_required(api_client, ghizer):
    assert download(api_client, "lake-status", ghizer).status_code == 401


def test_the_lake_report_uses_the_last_pass_of_the_period(client_for, officer, ghizer):
    """Not the newest result of all: that one may be from after the period."""
    client = client_for(officer)
    rows = csv_rows(download(client, "lake-status", ghizer, start="2026-07-01", end="2026-07-31"))

    lake = dict(zip(rows[0], next(row for row in rows if row[0] == "L-003"), strict=True))
    assert float(lake["Area (ha)"]) == pytest.approx(4.6)
    assert lake["Last satellite pass"] == "2026-07-15"
