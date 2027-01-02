from fastpulse.record import Record, WebSocketRecord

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