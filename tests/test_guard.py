import pytest

from fastpulse.record import Record
from http_helpers import *
import logging
import asyncio
from fastpulse.context import pulse_request_context

def test_app_responds_normally_when_emitter_fails(failing_emitter, caplog):
    caplog.set_level(logging.ERROR, logger="fastpulse")
    result = call(wrap(ok_app))
    assert result.exception is None
    assert result.status == 200
    assert result.body == b"hello"
    assert "Pulse failed to record request" in caplog.text

def test_app_error_is_not_swallowed_by_pulse_error(failing_emitter):
    result = call(wrap(raise_before_app))
    assert isinstance(result.exception, RuntimeError)
    assert not isinstance(result.status, ValueError)

def test_context_var_resets_even_when_emitter_fails(failing_emitter):
    async def scenario():
        await acall(wrap(ok_app))
        with pytest.raises(LookupError):
            pulse_request_context.get()
    asyncio.run(scenario())

def test_app_responds_fine_if_pulse_is_unable_to_input_request_id(records,caplog):
    caplog.set_level(logging.ERROR, logger="fastpulse")
    result = call(wrap(bad_headers_app))
    assert result.status == 200
    assert result.start["headers"] is None
    assert len(records) == 1
    assert "Pulse failed to send request_id" in caplog.text

def test_app_responds_fine_if_pulse_fails_with_parsing_query(records,caplog,monkeypatch):
    def bad_parse(*args, **kwargs):
        raise ValueError("bad query")
    monkeypatch.setattr("fastpulse.middleware.parse_qsl", bad_parse)
    result = call(wrap(ok_app), query = b"a=1")
    assert result.status == 200
    assert len(records) == 1
    record = records[0]
    assert record.redacted_query is None
    assert "Pulse failed to record query parameters" in caplog.text