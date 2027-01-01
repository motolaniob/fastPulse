from fastpulse.record import Record, WebSocketRecord, record_to_dict
import pytest
import json

def make_http_record(**overrides):
    fields = {
        "request_id": "ab12",
        "started_at_ms": 1700000000000.0,
        "duration_ms": 12.5,
        "method": "GET",
        "path": "/users/42",
        "response_bytes": 5,
        "completed": True,
    }
    fields.update(overrides)
    return Record(**fields)


def make_ws_record(**overrides):
    fields = {
        "request_id": "cd34",
        "started_at_ms": 1700000000000.0,
        "duration_ms": 250.0,
        "path": "/ws/echo",
        "accepted": True,
        "messages_in": 2,
        "messages_out": 2,
    }
    fields.update(overrides)
    return WebSocketRecord(**fields)

@pytest.mark.parametrize(("make_record","record_type"), [(make_http_record,"http"),(make_ws_record,"websocket"),])
def test_record_has_correct_request_type(make_record,record_type):
    result = record_to_dict(make_record())
    assert result["record_type"] == record_type

@pytest.mark.parametrize(("make_record","optional_fields"),[(make_http_record, ["status", "route_template", "redacted_query", "exception_type", "exception_traceback"]),
                           (make_ws_record,["route_template", "redacted_query", "close_code", "closed_by", "exception_type", "exception_traceback"])])
def test_optional_fields_with_none_values_are_kept_as_none(make_record,optional_fields):
    result = record_to_dict(make_record())
    for field in optional_fields:
        assert field in result
        assert result[field] is None


@pytest.mark.parametrize("make_record",[(make_http_record),(make_ws_record)])
def test_dict_survives_json_serialization(make_record):
    result = record_to_dict(make_record(redacted_query=["token", "room"]))
    assert result["redacted_query"] == ["token", "room"]
    assert json.loads(json.dumps(result)) == result

@pytest.mark.parametrize("bad_record",[ None,{},{"request_id": "ab12"},"Record",42,[make_http_record()],Record,])
def test_wrong_record_type_raises_type_error(bad_record):
    with pytest.raises(TypeError, match = "Expected a Record"):
        record_to_dict(bad_record)