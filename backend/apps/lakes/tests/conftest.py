import pytest

from apps.lakes import fetching, mapping
from apps.lakes.models import Lake

from .factories import FakeSource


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
