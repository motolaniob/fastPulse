import pytest
from http_helpers import *

@pytest.mark.parametrize("app", [ok_app, empty_app, chunked_app, no_headers_app])
def test_pulse_does_not_alter_asgi_app(app):
    bare = call(app)
    wrapped = call(wrap(app))
    assert bare.status == wrapped.status
    assert bare.body == wrapped.body
    wrapped_headers = wrapped.headers
    wrapped_headers.pop(b"x-pulse-request-id")
    assert bare.headers == wrapped_headers
    assert bare.messages[1:] == wrapped.messages[1:]
    assert len(wrapped.headers_list) == len(bare.headers_list) + 1

def test_app_headers_are_untouched_by_pulse():
    app_headers = [(b"x-app",b"1")]
    sent = []
    app = headers_probe(app_headers, sent)
    before = list(app_headers)
    result = call(wrap(app))
    assert app_headers == before
    assert len(app_headers) == 1
    assert b"x-pulse-request-id" not in [name for name, value in sent[0]["headers"]]
    assert b"x-pulse-request-id" in result.headers
    assert len(result.headers_list) == 2

def test_pulse_handles_headerless_http_responses():
    bare = call(no_headers_app)
    assert bare.headers_list == []
    wrapped = call(wrap(no_headers_app))
    assert wrapped.status == 200
    assert len(wrapped.headers_list) == 1
    assert b"x-pulse-request-id" in wrapped.headers

def test_pulse_handles_multi_chunk_body():
    result = call(wrap(chunked_app))
    message_list = [m for m in result.messages if m["type"] == "http.response.body"]
    assert message_list == [{"type": "http.response.body", "body": b"ab", "more_body": True}, {"type": "http.response.body", "body": b"cd", "more_body": False}]
    assert result.body == b"abcd"

@pytest.mark.parametrize(("chunks","expected"), [([b"ping123"], b"ping123"),([b"ping", b"123"], b"ping123"),(None, b""),])
def test_request_body_through_pulse_reaches_app(chunks,expected):
    result = call(wrap(echo_app), method="POST", body=chunks)
    assert result.status == 200
    assert result.body == expected
