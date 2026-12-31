import pytest
from http_helpers import *
from fastpulse.middleware import MAX_NUMBER_OF_KEYS, MAX_KEY_LENGTH

@pytest.mark.parametrize(["query_bytes", "expected_redacted_query"],[(b"",None),(b"a=1",["a"]),(b"a=1&b=2",["a","b"]),(b"a=1&a=2",["a"]),(b"flag",["flag"]),])
def test_query_parameters_get_read_by_pulse_without_affecting_request(query_bytes, expected_redacted_query,records):
    result = call(wrap(ok_app),query=query_bytes)
    assert len(records) == 1
    assert records[0].redacted_query == expected_redacted_query
    assert result.status == 200

def test_empty_keys_are_added_to_redacted_query(records):
    result = call(wrap(ok_app),query=b"=x")
    assert len(records) == 1
    assert records[0].redacted_query == ['']

def test_invalid_utf_8_in_query_bytes_does_not_break_the_app(records):
    result = call(wrap(ok_app),query=b"\xff\xfe=1")
    assert result.status == 200
    assert len(records) == 1
    assert records[0].redacted_query == ["\ufffd\ufffd"]

def test_huge_query_list_is_capped_to_50_and_does_not_crash_the_app(records):
    query = b"&".join(b"k%d=1" % i for i in range(10_000))
    result = call(wrap(ok_app),query=query)
    assert result.status == 200
    assert len(records) == 1
    assert len(records[0].redacted_query) <= MAX_NUMBER_OF_KEYS

def test_query_key_length_is_capped_to_64(records):
    query = b"a" * 10_000 + b"=1"
    result = call(wrap(ok_app), query=query)
    assert result.status == 200
    assert len(records) == 1
    assert len(records[0].redacted_query) == 1
    assert len(records[0].redacted_query[0]) == MAX_KEY_LENGTH

def test_two_keys_identical_post_truncation_collapse_to_one(records):
    query = b"a" * 100 + b"x=1&" + b"a" * 100 + b"y=1"
    result = call(wrap(ok_app), query=query)
    assert result.status == 200
    assert len(records) == 1
    assert len(records[0].redacted_query) == 1
    assert len(records[0].redacted_query[0]) == MAX_KEY_LENGTH

def test_query_values_never_appear_in_record(records):
    call(wrap(ok_app), query=b"token=SECRET123&password=hunter2")
    record = records[0]
    assert record.redacted_query == ["token","password"]
    assert "SECRET123" not in repr(record)
    assert "hunter2" not in repr(record)

def test_header_values_never_appear_in_record(records):
    result = call(wrap(ok_app), headers=[(b"authorization", b"Bearer SECRET_TOKEN_XYZ"),(b"cookie", b"session=SECRET_COOKIE")])
    assert result.status == 200
    record = records[0]
    assert "SECRET_TOKEN_XYZ" not in repr(record)
    assert "SECRET_COOKIE" not in repr(record)

def test_header_values_never_appear_in_record_even_if_there_is_an_error(records):
    result = call(wrap(raise_before_app), headers=[(b"authorization", b"Bearer SECRET_TOKEN_XYZ"),(b"cookie", b"session=SECRET_COOKIE")])
    assert result.status is None
    record = records[0]
    assert "SECRET_TOKEN_XYZ" not in repr(record)
    assert "SECRET_COOKIE" not in repr(record)