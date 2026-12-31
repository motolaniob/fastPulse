from dataclasses import dataclass
import asyncio
from fastpulse.context import pulse_request_context
from fastpulse.middleware import FastPulseMiddleware


def make_scope(method = "GET", path = "/", query = b"",headers = None ,scope_type = "http"):
    if headers:
        headers = list(headers)
    else: headers = []
    return {"type":scope_type.lower(),"asgi": {"version":"3.0"}, "http_version":"1.1", "method":method.upper(),"scheme":"http", "path":path,"raw_path":path.encode(),"query_string":query,"root_path":"","headers":headers,"server":("testserver", 80),"client":("testclient", 5000),}

def make_receive(body = None):
    if not body:
        body = [b""]
    else:
        body = list(body)
    count = [0]
    async def responses():
        if count[0] >= len(body):
            return {"type": "http.disconnect"}
        else:
            current = body[count[0]]
            count[0] = count[0]+1
            return {"type": "http.request","body":current, "more_body":count[0] < len(body)}
    return responses

def make_send():
    message_list = []
    async def send(message):
        message_list.append(message)
    return send, message_list


@dataclass
class Result:
    messages: list
    exception: Exception | None
    scope: dict

    @property
    def start(self):
        for message in self.messages:
            if message["type"] == "http.response.start":
                return message
        return None

    @property
    def status(self):
        if self.start is None:
            return None
        else:
            return self.start["status"]

    @property
    def headers(self):
        headers = {}
        if self.start:
            headers = dict(self.start.get("headers", []))
        return headers

    @property
    def headers_list(self):
        headers = []
        if self.start:
            headers = list(self.start.get("headers", []))
        return headers

    @property
    def body(self):
        bodies = b""
        for message in self.messages:
            if message["type"] == "http.response.body":
                bodies = bodies + message.get("body", b"")
        return bodies

async def acall(app, method = "GET", path = "/", query = b"",headers = None ,body = None):
    scope = make_scope(method = method, path = path, query = query, headers = headers)
    receive = make_receive(body)
    send,messages = make_send()
    exception = None
    try:
        await app(scope, receive, send)
    except Exception as e:
        exception = e

    return Result(messages=messages, exception=exception, scope=scope)

def call(app, **kwargs):
    return asyncio.run(acall(app, **kwargs))

async def ok_app(scope, receive, send):
    await send({"type": "http.response.start", "status": 200, "headers": [(b"content-type", b"text/plain"), (b"x-app", b"1")]})
    await send({"type": "http.response.body", "body": b"hello"})

def slow(delay):
    async def app(scope, receive, send):
        await asyncio.sleep(delay)
        await send({"type": "http.response.start", "status": 200,"headers": [(b"content-type", b"text/plain"), (b"x-app", b"1")]})
        await send({"type": "http.response.body", "body": b"hello"})
    return app

async def start_only_app(scope, receive, send):
    await send({"type": "http.response.start", "status": 200, "headers": []})

async def raise_before_app(scope, receive, send):
    raise RuntimeError("boom")

async def raise_after_start_app(scope, receive, send):
    await send({"type": "http.response.start", "status": 200, "headers": []})
    raise RuntimeError("late boom")

async def raise_mid_body_app(scope, receive, send):
    await send({"type": "http.response.start", "status": 200, "headers": []})
    await send({"type": "http.response.body", "body": b"ab", "more_body": True})
    raise RuntimeError("mid boom")

async def empty_app(scope, receive, send):
    await send({"type": "http.response.start", "status": 200, "headers": []})
    await send({"type": "http.response.body", "body": b""})

async def chunked_app(scope, receive, send):
    await send({"type": "http.response.start", "status": 200, "headers": []})
    await send({"type": "http.response.body", "body": b"ab", "more_body": True})
    await send({"type": "http.response.body", "body": b"cd", "more_body": False})

async def no_headers_app(scope, receive, send):
    await send({"type": "http.response.start", "status": 200})
    await send({"type": "http.response.body", "body": b"x"})

async def echo_app(scope, receive, send):
    more_body = True
    buffer = b""
    while more_body:
        request = await receive()
        buffer += request.get("body", b"")
        more_body = request.get("more_body", False)
    await send({"type": "http.response.start", "status": 200, "headers": []})
    await send({"type": "http.response.body", "body": buffer, "more_body": False})


class AppError(Exception):
    pass

async def raise_custom_app(scope, receive, send):
    raise AppError("custom")

async def hang_app(scope, receive, send):
    event = asyncio.Event()
    await event.wait()

async def bad_headers_app(scope, receive, send):
    await send({"type": "http.response.start", "status": 200, "headers": None})
    await send({"type": "http.response.body", "body": b"x", "more_body": False})


def headers_probe(headers, sent):
    async def app(scope, receive, send):
        start = {"type": "http.response.start", "status": 200, "headers": headers}
        sent.append(start)
        await send(start)
        await send({"type": "http.response.body", "body": b"hello", "more_body": False})
    return app

def wrap(app):
    return FastPulseMiddleware(app)

def context_probe(sink, delay = 0):
    async def reporter_(scope, receive, send):
        await asyncio.sleep(delay)
        sink.append(pulse_request_context.get().request_id)
        await send({"type": "http.response.start", "status": 200, "headers": [(b"content-type", b"text/plain"), (b"x-app", b"1")]})
        await send({"type": "http.response.body", "body": b"hello"})
    return reporter_

def asgi_args_probe(sink):
    async def app(scope, receive, send):
        sink.append((scope,receive,send))
    return app

