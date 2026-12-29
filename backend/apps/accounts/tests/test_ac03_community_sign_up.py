"""AC-03 (FC-16): a community member can sign up with phone number and village.

The screens are in the Android app; this is the backend API the app calls.

Acceptance criteria:
- Sign-up needs a phone number, a one-time code and a village.
- The new account gets the community role.
- The consent text is shown before the number is saved.
"""

import re
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts import services
from apps.accounts.consent import CONSENT_VERSION
from apps.accounts.models import PhoneVerification, Role, SignInToken, User
from apps.places.models import Valley, Village

pytestmark = pytest.mark.django_db

CONSENT_URL = reverse("accounts:consent")
SEND_URL = reverse("accounts:send-code")
SIGN_UP_URL = reverse("accounts:sign-up")
SIGN_IN_CODE_URL = reverse("accounts:sign-in-code")
SIGN_IN_URL = reverse("accounts:community-sign-in")
PHONE = "+923001234567"


@pytest.fixture
def sent_codes(monkeypatch):
    """Catch SMS texts instead of sending them; returns the list of (phone, text)."""
    sent = []
    monkeypatch.setattr(
        "apps.accounts.sms.send_sms", lambda phone, text: sent.append((phone, text))
    )
    return sent


def code_from(sent_codes):
    return re.search(r"\b(\d{6})\b", sent_codes[-1][1]).group(1)


def send_code(api_client, phone="0300-1234567", **overrides):
    body = {"phone": phone, "consent_accepted": True, "consent_version": CONSENT_VERSION}
    return api_client.post(SEND_URL, {**body, **overrides}, format="json")


def sign_up(api_client, code, village, **overrides):
    body = {
        "phone": PHONE,
        "code": code,
        "village": village.pk if village else None,
        "consent_accepted": True,
        "consent_version": CONSENT_VERSION,
    }
    return api_client.post(SIGN_UP_URL, {**body, **overrides}, format="json")


# ---------- consent comes first ----------


def test_consent_text_is_public(api_client):
    body = api_client.get(CONSENT_URL).json()

    assert body["version"] == CONSENT_VERSION
    assert "phone number" in body["text"]


def test_number_is_not_saved_without_accepting_consent(api_client, sent_codes):
    response = send_code(api_client, consent_accepted=False)

    assert response.status_code == 400
    assert "consent_accepted" in response.json()
    assert not PhoneVerification.objects.exists()
    assert sent_codes == []


def test_number_is_not_saved_for_an_old_consent_text(api_client, sent_codes):
    response = send_code(api_client, consent_version="2020-01")

    assert response.status_code == 400
    assert "consent_version" in response.json()
    assert not PhoneVerification.objects.exists()


# ---------- the one-time code ----------


def test_sends_a_six_digit_code_by_sms(api_client, sent_codes):
    response = send_code(api_client)

    assert response.status_code == 202
    assert sent_codes[0][0] == PHONE  # 0300-1234567 is stored as +923001234567
    assert re.search(r"\b\d{6}\b", sent_codes[0][1])


def test_only_a_hash_of_the_code_is_stored(api_client, sent_codes):
    send_code(api_client)

    stored = PhoneVerification.objects.get()
    assert code_from(sent_codes) not in stored.code_hash


@pytest.mark.parametrize("phone", ["12345", "+441234567890", "0300123456", "042-35761999"])
def test_rejects_a_number_that_is_not_pakistani_mobile(api_client, sent_codes, phone):
    response = send_code(api_client, phone=phone)

    assert response.status_code == 400
    assert "phone" in response.json()


def test_asks_to_wait_before_a_new_code(api_client, sent_codes):
    send_code(api_client)

    response = send_code(api_client)

    assert response.status_code == 429
    assert len(sent_codes) == 1


# ---------- sign-up ----------


def test_creates_a_community_member_in_the_chosen_village(api_client, sent_codes, pilot_village):
    send_code(api_client)

    response = sign_up(api_client, code_from(sent_codes), pilot_village)

    assert response.status_code == 201
    user = User.objects.get(phone=PHONE)
    assert user.role == Role.COMMUNITY
    assert user.village == pilot_village
    assert user.consent_version == CONSENT_VERSION
    assert user.consented_at is not None
    assert not user.has_usable_password()
    body = response.json()
    assert body["token"] == SignInToken.objects.get(user=user).key
    assert body["user"]["role"] == "community"


def test_needs_the_right_code(api_client, sent_codes, pilot_village):
    send_code(api_client)
    wrong = "000000" if code_from(sent_codes) != "000000" else "111111"

    response = sign_up(api_client, wrong, pilot_village)

    assert response.status_code == 400
    assert not User.objects.filter(phone=PHONE).exists()


def test_needs_a_village(api_client, sent_codes, pilot_village):
    send_code(api_client)

    response = sign_up(api_client, code_from(sent_codes), None)

    assert response.status_code == 400
    assert "village" in response.json()


def test_village_must_be_in_a_pilot_valley(api_client, sent_codes):
    other = Village.objects.create(
        name="Karimabad", valley=Valley.objects.create(name="Hunza", district="Hunza")
    )
    send_code(api_client)

    response = sign_up(api_client, code_from(sent_codes), other)

    assert response.status_code == 400
    assert "village" in response.json()


def test_code_works_only_once(api_client, sent_codes, pilot_village):
    send_code(api_client)
    code = code_from(sent_codes)
    sign_up(api_client, code, pilot_village)
    User.objects.filter(phone=PHONE).delete()

    response = sign_up(api_client, code, pilot_village)

    assert response.status_code == 400


def test_code_ends_after_five_minutes(api_client, sent_codes, pilot_village):
    send_code(api_client)
    PhoneVerification.objects.update(expires_at=timezone.now() - timedelta(seconds=1))

    response = sign_up(api_client, code_from(sent_codes), pilot_village)

    assert response.status_code == 400


def test_code_stops_after_five_wrong_tries(api_client, sent_codes, pilot_village):
    send_code(api_client)
    code = code_from(sent_codes)
    wrong = "000000" if code != "000000" else "111111"
    for _ in range(5):
        sign_up(api_client, wrong, pilot_village)

    response = sign_up(api_client, code, pilot_village)

    assert response.status_code == 400
    assert not User.objects.filter(phone=PHONE).exists()


def test_a_registered_number_cannot_sign_up_again(api_client, sent_codes, pilot_village):
    send_code(api_client)
    sign_up(api_client, code_from(sent_codes), pilot_village)

    response = send_code(api_client)

    assert response.status_code == 400
    assert "already registered" in response.json()["phone"][0]


def test_community_members_cannot_sign_in_on_the_web(api_client, sent_codes, pilot_village):
    send_code(api_client)
    sign_up(api_client, code_from(sent_codes), pilot_village)

    response = api_client.post(
        reverse("auth:sign-in"), {"email": "x@example.org", "password": "anything"}, format="json"
    )

    assert response.status_code == 400


def test_villages_for_the_picker_are_public(api_client):
    villages = api_client.get(reverse("places:villages")).json()

    assert {"Gupis", "Booni"} <= {village["name"] for village in villages}
    assert all(village["valley"] in {"Ghizer", "Chitral"} for village in villages)


# ---------- a member comes back ----------


@pytest.fixture
def member(db, pilot_village):
    return User.objects.create_user(
        phone=PHONE, village=pilot_village, consent_version=CONSENT_VERSION
    )


def ask_to_sign_in(api_client, phone="0300-1234567"):
    return api_client.post(SIGN_IN_CODE_URL, {"phone": phone}, format="json")


def community_sign_in(api_client, code, phone=PHONE):
    return api_client.post(SIGN_IN_URL, {"phone": phone, "code": code}, format="json")


def test_a_member_signs_in_again_with_a_new_code(api_client, sent_codes, member):
    assert ask_to_sign_in(api_client).status_code == 202

    answer = community_sign_in(api_client, code_from(sent_codes))

    assert answer.status_code == 200
    assert answer.json()["user"]["id"] == member.pk
    token = answer.json()["token"]
    me = api_client.get(reverse("auth:me"), HTTP_AUTHORIZATION=f"Token {token}")
    assert me.status_code == 200
    member.refresh_from_db()
    assert member.last_login is not None


def test_a_code_signs_in_only_once(api_client, sent_codes, member):
    ask_to_sign_in(api_client)
    code = code_from(sent_codes)
    community_sign_in(api_client, code)

    assert community_sign_in(api_client, code).status_code == 400


@pytest.mark.parametrize("state", ["not registered", "switched off"])
def test_only_an_active_member_gets_a_sign_in_code(api_client, sent_codes, member, state):
    if state == "switched off":
        member.is_active = False
        member.save()
    phone = PHONE if state == "switched off" else "03451234567"

    answer = ask_to_sign_in(api_client, phone)

    assert answer.status_code == 400
    assert "no account yet" in answer.json()["phone"][0]
    assert sent_codes == []


def test_a_member_who_was_switched_off_after_the_code(api_client, sent_codes, member):
    ask_to_sign_in(api_client)
    User.objects.filter(pk=member.pk).update(is_active=False)

    assert community_sign_in(api_client, code_from(sent_codes)).status_code == 400
    assert services.sign_in_community_member(PHONE, code_from(sent_codes)) is None


# ---------- values that make no sense ----------


@pytest.mark.parametrize("name", ["12345", "....", "A1"])
def test_a_name_needs_letters(api_client, sent_codes, member, name):
    client = APIClient()
    client.force_authenticate(member)

    answer = client.patch(reverse("auth:me"), {"full_name": name}, format="json")

    assert answer.status_code == 400
    assert "at least 2 letters" in answer.json()["full_name"][0]


def test_a_name_in_urdu_is_fine(member):
    client = APIClient()
    client.force_authenticate(member)

    answer = client.patch(reverse("auth:me"), {"full_name": "عبداللہ"}, format="json")

    assert answer.status_code == 200
