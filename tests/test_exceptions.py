import pytest
import asyncio
from http_helpers import *

def test_pulse_records_error_before_http_start_and_user_still_sees_exception(records):
    result = call(wrap(raise_before_app))
    assert isinstance(result.exception, RuntimeError)
    assert len(records) == 1
    record = records[0]
    assert record.status is None
    assert record.response_bytes == 0
    assert record.completed is False
    assert record.exception_type == "RuntimeError"
    assert isinstance(record.exception_traceback, str)
    assert "boom" in record.exception_traceback

def test_pulse_records_error_after_http_start_and_user_still_sees_exception(records):
    result = call(wrap(raise_after_start_app))
    assert isinstance(result.exception, RuntimeError)
    assert len(records) == 1
    record = records[0]
    assert record.status == 200
    assert record.completed is False
    assert b"x-pulse-request-id" in result.headers
    assert record.exception_type == "RuntimeError"

def test_pulse_records_partial_response_when_app_raises_mid_body(records):
    result = call(wrap(raise_mid_body_app))
    assert isinstance(result.exception, RuntimeError)
    assert len(records) == 1
    record = records[0]
    assert record.response_bytes == 2
    assert record.status == 200
    assert record.completed is False
    assert record.exception_type == "RuntimeError"

@pytest.mark.parametrize(("app","expected"), [(raise_before_app,"RuntimeError"),(raise_custom_app,"AppError")])
def test_pulse_records_exception_type_correctly_as_a_string(app, expected,records):
    result = call(wrap(app))
    assert len(records) == 1
    record = records[0]
    assert record.exception_type == expected

def test_pulse_records_when_request_is_cancelled(records):
    async def scenario():
        task = asyncio.create_task(acall(wrap(hang_app)))
        await asyncio.sleep(0.05)
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
    asyncio.run(scenario())
    assert len(records) == 1
    record = records[0]
    assert record.completed is False
    assert record.status is None
    assert record.exception_type is None