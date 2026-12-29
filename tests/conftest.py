import pytest

@pytest.fixture(autouse=True)
def records(monkeypatch):
    records = []
    monkeypatch.setattr('fastpulse.middleware.emitter', records.append)
    return records

@pytest.fixture
def failing_emitter(monkeypatch):
    def boom(record):
        raise ValueError("emit failed")
    monkeypatch.setattr("fastpulse.middleware.emitter", boom)