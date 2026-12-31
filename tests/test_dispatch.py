from fastpulse.record import Record, WebSocketRecord
from ws_helpers import *
from http_helpers import *
import asyncio

def forwarding_asgi_args(scope_type):
    scope = make_scope(scope_type=scope_type)
    async def receive():
        return {}
    async def send(message):
        pass
    return scope, receive, send


def test_lifespan_is_forwarded_untouched(records):
    sink = []
    scope, receive, send = forwarding_asgi_args("lifespan")
    asyncio.run(wrap(asgi_args_probe(sink))(scope,receive,send))
    assert len(sink) == 1
    assert sink[0][0] is scope
    assert sink[0][1] is receive
    assert sink[0][2] is send
    assert len(records) == 0


def test_websocket_scope_is_forwarded_to_websocket_handler(records):
    sink = []
    scope, receive, send = forwarding_asgi_args("websocket")
    asyncio.run(wrap(asgi_args_probe(sink))(scope,receive,send))
    assert len(sink) == 1
    assert sink[0][0] is scope
    assert isinstance(records[0], WebSocketRecord)

def test_pulse_is_callable_as_an_asgi_middleware():
    middleware = FastPulseMiddleware(ok_app)
    assert callable(middleware)
    assert "request_id" in Record.__dataclass_fields__