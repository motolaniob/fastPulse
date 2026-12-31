import pytest
from dataclasses import FrozenInstanceError

from fastpulse.record import Record
from http_helpers import *
import time

def test_record_contains_expected_fields(records):
    call(wrap(ok_app), method = "GET", path = "/hello")
    assert len(records) == 1
    record = records[0]
    assert record.method == "GET"
    assert record.path == "/hello"
    assert record.status == 200
    assert record.exception_type is None
    assert record.exception_traceback is None
    assert record.route_template is None
    assert record.redacted_query is None
    assert record.completed is True

@pytest.mark.parametrize(("app","expected"), [(ok_app,5), (empty_app,0), (chunked_app,4),])
def test_bytes_are_counted_correctly(app,expected,records):
    call(wrap(app))
    assert records[0].response_bytes == expected

@pytest.mark.parametrize(("app","expected"), [(ok_app,True), (start_only_app,False), (chunked_app,True),])
def test_completed_status_is_recorded_correctly(app,expected,records):
    call(wrap(app))
    assert records[0].completed == expected

@pytest.mark.parametrize("app", [ok_app,start_only_app,raise_before_app])
def test_there_is_one_record_per_app_call(app,records):
    call(wrap(app))
    assert len(records) == 1

def test_started_at_ms_is_recorded_correctly(records):
    before = time.time() * 1000
    call(wrap(ok_app))
    after = time.time() * 1000
    assert before <= records[0].started_at_ms <= after

def test_duration_ms_is_recorded_correctly(records):
    call(wrap(slow(0.05)))
    assert 45 <= records[0].duration_ms < 1000

def test_verify_record_is_frozen(records):
    call(wrap(ok_app))
    with pytest.raises(FrozenInstanceError):
        records[0].status = 500

def test_record_is_taken_even_if_app_raises(records):
    call(wrap(raise_before_app))
    record = records[0]
    assert record.status is None
    assert record.response_bytes == 0
    assert record.exception_type == "RuntimeError"
    assert record.completed is False