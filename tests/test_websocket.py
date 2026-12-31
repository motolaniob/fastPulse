import pytest
from http_helpers import *
from ws_helpers import *
from fastpulse.context import pulse_request_context, WebSocketState

def test_normal_client_disconnect_is_recorded_correctly(records):
    result = call_ws(ws_echo_app,events = [{"type": "websocket.receive", "text": "a"},{"type": "websocket.receive", "text": "b"},{"type": "websocket.disconnect", "code": 1000}])
    assert result.exception is None
    assert len(records) == 1
    record = records[0]
    assert record.accepted is True
    assert record.messages_in == 2
    assert record.messages_out == 2
    assert record.closed_by == "client"
    assert record.close_code == 1000
    assert record.exception_type is None

def test_server_closes_web_socket_connection_and_that_first_close_code_is_not_overwritten(records):
    call_ws(ws_server_close_app,events = [{"type": "websocket.receive", "text": "x"},{"type": "websocket.disconnect", "code": 1001}])
    assert len(records) == 1
    record = records[0]
    assert record.closed_by == "server"
    assert record.close_code == 1000

def test_server_rejects_web_socket_handshake(records):
    result = call_ws(ws_reject_app)
    assert len(records) == 1
    record = records[0]
    assert record.accepted is False
    assert result.accept is None
    assert record.close_code == 4404
    assert record.closed_by == "server"
    assert record.messages_in == 0
    assert record.messages_out == 0

def test_record_is_retained_when_web_socket_raises_mid_connection(records):
    result = call_ws(ws_raise_app, events =[{"type": "websocket.receive", "text":"x"}] )
    assert len(records) == 1
    record = records[0]
    assert isinstance(result.exception, RuntimeError)
    assert record.exception_type == "RuntimeError"
    assert record.accepted is True
    assert record.messages_in == 1
    assert "ws-boom" in record.exception_traceback
    assert record.closed_by is None

def test_redacted_query_is_recorded_correctly(records):
    call_ws(ws_echo_app, query = b"token=SECRET123&room=1", events = [{"type": "websocket.disconnect", "code": 1000}])
    assert len(records) == 1
    record = records[0]
    assert record.redacted_query == ["token", "room"]
    assert "SECRET123" not in repr(record)

def test_websocket_text_and_byte_messages_are_both_counted(records):
    result = call_ws(ws_echo_app, events = [{"type": "websocket.receive", "text": "a"},{"type":"websocket.receive", "bytes": b"\x01"},{"type": "websocket.disconnect", "code": 1000}])
    assert len(records) == 1
    record = records[0]
    assert record.messages_in == 2
    assert record.messages_out == 2
    sent_events = [r for r in result.messages if r["type"] == "websocket.send"]
    assert len(sent_events) == 2
    assert sent_events[0]["text"] == "a"
    assert sent_events[1]["bytes"] == b"\x01"

def test_request_id_is_added_to_websocket_accept_headers(records):
    result = call_ws(ws_echo_app)
    assert (b"x-pulse-request-id", records[0].request_id.encode()) in result.accept["headers"]

def test_websocket_headers_are_not_mutated_by_pulse(records):
    headers = [(b"x-app",b"1")]
    accept_message = []
    result = call_ws(ws_headers_probe(headers,accept_message))
    assert headers == [(b"x-app",b"1")]
    assert accept_message[0]["headers"] == [(b"x-app",b"1")]
    assert len(records) == 1
    record = records[0]
    assert (b"x-app",b"1") in result.accept["headers"]
    assert (b"x-pulse-request-id", records[0].request_id.encode()) in result.accept["headers"]


def test_rejected_handshake_has_no_header(records):
    result = call_ws(ws_reject_app)
    assert result.accept is None
    assert result.messages == [{"type": "websocket.close", "code": 4404}]

def test_websocket_context_is_visible_inside_the_app(records):
    sink = []
    call_ws(ws_context_probe(sink))
    assert len(records) == 1
    assert len(sink) == 1
    assert isinstance(sink[0], WebSocketState)
    assert sink[0].request_id == records[0].request_id


def test_websocket_context_is_reset_after_the_call(records):
    async def scenario():
        await acall_ws(ws_echo_app)
        return pulse_request_context.get(None)

    assert asyncio.run(scenario()) is None
    assert len(records) == 1