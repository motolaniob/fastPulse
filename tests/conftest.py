import pytest

@pytest.fixture(autouse=True)
def records(monkeypatch):
    records = []
    monkeypatch.setattr('fastpulse.middleware.emitter', records.append)
    return records