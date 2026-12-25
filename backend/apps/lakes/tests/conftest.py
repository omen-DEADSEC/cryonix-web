import pytest

from apps.lakes import fetching, mapping, weather
from apps.lakes.models import Lake

from .factories import FakeSource, FakeWeather


@pytest.fixture
def fake_source(monkeypatch):
    source = FakeSource()
    monkeypatch.setattr(fetching, "get_source", lambda: source)
    monkeypatch.setattr(mapping, "get_source", lambda: source)
    return source


@pytest.fixture
def badswat(db):
    """L-001 of the sample history (Ghizer), last seen on 12 December."""
    return Lake.objects.get(code="L-001")


@pytest.fixture
def immit(db):
    """L-002 of the sample history (Ghizer), at Advisory."""
    return Lake.objects.get(code="L-002")


@pytest.fixture
def tildas(db):
    """L-003 of the sample history (Ghizer), at Baseline, past maximum 4.6 ha."""
    return Lake.objects.get(code="L-003")


@pytest.fixture(autouse=True)
def fake_weather(monkeypatch):
    """No test asks the real weather service."""
    source = FakeWeather()
    monkeypatch.setattr(weather, "get_source", lambda: source)
    return source
