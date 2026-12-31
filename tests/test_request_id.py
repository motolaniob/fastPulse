import pytest
from http_helpers import *

def test_pulse_request_id_in_header_matches_record(records):
    result = call(wrap(ok_app))
    assert len(records) == 1
    assert result.headers[b"x-pulse-request-id"].decode() == records[0].request_id

def test_unique_pulse_request_ids(records):
    result_1 = call(wrap(ok_app))
    result_2 = call(wrap(ok_app))
    assert result_1.headers[b"x-pulse-request-id"] != result_2.headers[b"x-pulse-request-id"]
    assert len(records) == 2
    assert records[0].request_id != records[1].request_id

def test_only_http_start_has_headers_and_pulse_request_id():
    result = call(wrap(chunked_app))
    starts = [m for m in result.messages if m["type"] == "http.response.start"]
    assert len(starts) == 1
    assert b"x-pulse-request-id" in [name for name,value in starts[0]["headers"]]
    non_starts = [m for m in result.messages if m["type"] != "http.response.start"]
    for x in non_starts:
        assert "headers" not in x

def test_even_if_body_is_not_sent_pulse_request_id_exists_in_pulse_records(records):
    result = call(wrap(raise_before_app))
    assert result.start is None
    assert result.headers_list == []
    assert isinstance(result.exception, RuntimeError)
    assert len(records) == 1
    assert records[0].request_id
