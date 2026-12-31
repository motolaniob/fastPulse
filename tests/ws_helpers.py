from dataclasses import dataclass
from fastpulse.context import pulse_request_context
from http_helpers import make_scope, make_send, wrap
import asyncio

def make_ws_receive(events = None):
    events = [{"type": "websocket.connect"}] + list(events or [])
    count = [0]
    async def responses():
        if count[0] >= len(events):
            return {"type": "websocket.disconnect", "code": 1005}
        else:
            current = events[count[0]]
            count[0] = count[0] + 1
            return current
    return responses

@dataclass
class WsResult:
    messages: list
    exception: Exception | None
    scope: dict
    @property
    def accept(self):
        for message in self.messages:
            if message["type"] == "websocket.accept":
                return message
        return None


async def acall_ws(app, path = "/ws", query =b"", headers = None, events = None):
    scope = make_scope(scope_type="websocket",path= path,query=query, headers = headers,)
    send, messages = make_send()
    exception = None
    try:
        await wrap(app)(scope, make_ws_receive(events = events),send)
    except Exception as e:
        exception = e
    return WsResult(messages=messages, exception=exception, scope=scope)

def call_ws(app, **kwargs):
    return asyncio.run(acall_ws(app, **kwargs))

async def ws_echo_app(scope, receive, send):
    await receive()
    await send({"type": "websocket.accept"})
    while True:
        message = await receive()
        if message["type"] == "websocket.disconnect":
            return
        if message.get("text") is not None:
            await send({"type": "websocket.send", "text": message["text"]})
        else:
            await send({"type": "websocket.send", "bytes": message["bytes"]})

async def ws_server_close_app(scope, receive, send):
    await receive()
    await send({"type": "websocket.accept"})
    await receive()
    await send({"type": "websocket.close", "code": 1000})
    await receive()

async def ws_reject_app(scope, receive, send):
    await receive()
    await send({"type": "websocket.close", "code": 4404})

async def ws_raise_app(scope, receive, send):
    await receive()
    await send({"type": "websocket.accept"})
    await receive()
    raise RuntimeError("ws-boom")

def ws_headers_probe(headers, accept_message):
    async def app(scope, receive, send):
        await receive()
        start = {"type": "websocket.accept", "headers": headers}
        accept_message.append(start)
        await send(start)
        await send({"type": "websocket.close", "code": 1000})
    return app

def ws_context_probe(sink):
    async def app(scope, receive, send):
        await receive()
        sink.append(pulse_request_context.get())
        await send({"type": "websocket.accept"})
        await send({"type": "websocket.close", "code": 1000})
    return app